import datetime
import json
import os
import sqlite3
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from unittest.mock import patch

from backend import salon_api


class AdminFeaturesApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_db_path = salon_api.DB_PATH
        salon_api.DB_PATH = f"{self.temp_dir.name}\\test.db"
        conn = sqlite3.connect(salon_api.DB_PATH)
        conn.execute(
            """
            CREATE TABLE business_settings (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                business_name TEXT NOT NULL,
                phone TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                address TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL,
                updated_by TEXT NOT NULL DEFAULT ''
            )
            """
        )
        conn.execute(
            """
            INSERT INTO business_settings (id, business_name, updated_at)
            VALUES (1, 'Royal Saloon & Beauty Hub', ?)
            """,
            (datetime.datetime.now().isoformat(timespec="seconds"),),
        )
        conn.commit()
        conn.close()
        salon_api.init_db()
        self.server = salon_api.ThreadingHTTPServer(("127.0.0.1", 0), salon_api.SalonHandler)
        self.server_thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.server_thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"
        self.admin_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            self.admin_opener,
            "POST",
            "/api/auth/setup",
            {
                "name": "Salon Admin",
                "username": "salonadmin",
                "email": "admin@example.test",
                "password": "Admin!Password123",
            },
        )
        self.assertEqual(status, 201)

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join(timeout=3)
        salon_api.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def request(self, opener, method: str, path: str, payload: dict | None = None, headers: dict | None = None) -> tuple[int, dict]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        request_headers = {"Content-Type": "application/json"}
        request_headers.update(headers or {})
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=request_headers,
            method=method,
        )
        try:
            with opener.open(request, timeout=5) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            status = error.code
            body = json.loads(error.read().decode("utf-8"))
            error.close()
            return status, body

    def test_auto_clock_out_closes_at_2200_and_recovers_stale_shifts(self) -> None:
        conn = salon_api.get_conn()
        try:
            user = conn.execute("SELECT id FROM users WHERE username = ?", ("salonadmin",)).fetchone()
            self.assertIsNotNone(user)
            work_date = datetime.date(2025, 5, 12)
            clock_in = datetime.datetime(2025, 5, 12, 8, 15, tzinfo=salon_api.NAIROBI_TIME_ZONE)
            conn.execute(
                "INSERT INTO attendance_records (id, user_id, work_date, clock_in, clock_out, created_at) VALUES (?, ?, ?, ?, '', ?)",
                ("test-today", user["id"], work_date.isoformat(), clock_in.isoformat(), clock_in.isoformat()),
            )
            conn.execute(
                "INSERT INTO attendance_records (id, user_id, work_date, clock_in, clock_out, created_at) VALUES (?, ?, ?, ?, '', ?)",
                ("test-stale", user["id"], (work_date - datetime.timedelta(days=1)).isoformat(), (clock_in - datetime.timedelta(days=1)).isoformat(), clock_in.isoformat()),
            )

            before_cutoff = datetime.datetime(2025, 5, 12, 21, 59, tzinfo=salon_api.NAIROBI_TIME_ZONE)
            self.assertEqual(salon_api._auto_clock_out_open_shifts(conn, before_cutoff), 1)
            today_record = conn.execute("SELECT clock_out FROM attendance_records WHERE id = ?", ("test-today",)).fetchone()
            self.assertEqual(today_record["clock_out"], "")
            stale_record = conn.execute("SELECT clock_out FROM attendance_records WHERE id = ?", ("test-stale",)).fetchone()
            self.assertEqual(stale_record["clock_out"], "2025-05-11T22:00:00+03:00")

            at_cutoff = datetime.datetime(2025, 5, 12, 22, 0, tzinfo=salon_api.NAIROBI_TIME_ZONE)
            self.assertEqual(salon_api._auto_clock_out_open_shifts(conn, at_cutoff), 1)
            today_record = conn.execute("SELECT clock_out FROM attendance_records WHERE id = ?", ("test-today",)).fetchone()
            self.assertEqual(today_record["clock_out"], "2025-05-12T22:00:00+03:00")
            conn.commit()
        finally:
            conn.close()

    def test_auto_clock_out_cron_requires_configured_secret(self) -> None:
        with patch.dict(os.environ, {"CRON_SECRET": "test-cron-secret"}):
            status, _ = self.request(self.admin_opener, "GET", "/api/attendance/auto-clock-out")
            self.assertEqual(status, 401)
            status, response = self.request(
                self.admin_opener,
                "GET",
                "/api/attendance/auto-clock-out",
                headers={"Authorization": "Bearer test-cron-secret"},
            )
            self.assertEqual(status, 200)
            self.assertIn("closed_count", response)

    def test_employee_cannot_clock_in_after_2200_kenya_time(self) -> None:
        status, _ = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Night Shift Staff",
                "username": "nightstaff",
                "email": "nightstaff@example.test",
                "phone": "",
                "job_title": "Stylist",
                "password": "Employee!Password123",
            },
        )
        self.assertEqual(status, 201)
        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "nightstaff", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/change-password",
            {"new_password": "Employee!NewPassword456"},
        )
        self.assertEqual(status, 200)

        frozen_now = datetime.datetime(2025, 5, 12, 22, 0, tzinfo=salon_api.NAIROBI_TIME_ZONE)
        conn = salon_api.get_conn()
        try:
            user = conn.execute("SELECT id FROM users WHERE username = ?", ("nightstaff",)).fetchone()
            clock_in = datetime.datetime(2025, 5, 12, 8, 15, tzinfo=salon_api.NAIROBI_TIME_ZONE)
            conn.execute(
                "INSERT INTO attendance_records (id, user_id, work_date, clock_in, clock_out, created_at) VALUES (?, ?, ?, ?, '', ?)",
                ("night-shift-record", user["id"], "2025-05-12", clock_in.isoformat(), clock_in.isoformat()),
            )
            conn.commit()
        finally:
            conn.close()

        with patch.object(salon_api, "_nairobi_now", return_value=frozen_now):
            status, response = self.request(
                employee_opener,
                "POST",
                "/api/employee/attendance/clock-out",
            )
        self.assertEqual(status, 200)
        self.assertTrue(response["auto_closed"])
        self.assertEqual(response["record"]["clock_out"], "2025-05-12T22:00:00+03:00")

        with patch.object(salon_api, "_nairobi_now", return_value=frozen_now):
            status, response = self.request(
                employee_opener,
                "POST",
                "/api/employee/attendance/clock-in",
                {"attendance_code": "unused-after-cutoff"},
            )
        self.assertEqual(status, 400)
        self.assertIn("try again tomorrow", response["error"].lower())

    def test_settings_are_saved_and_recorded_without_sensitive_values(self) -> None:
        status, response = self.request(
            self.admin_opener,
            "PATCH",
            "/api/settings/business",
            {
                "business_name": "Royal Studio",
                "phone": "+254700000000",
                "email": "hello@royal.example",
                "address": "Nairobi",
                "opening_time": "10:00",
                "closing_time": "18:00",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["settings"]["business_name"], "Royal Studio")

        status, response = self.request(
            self.admin_opener,
            "PATCH",
            "/api/auth/profile",
            {
                "name": "Updated Salon Admin",
                "email": "updated.admin@example.test",
                "phone": "+254711111111",
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["user"]["name"], "Updated Salon Admin")
        self.assertEqual(response["user"]["email"], "updated.admin@example.test")
        self.assertEqual(response["user"]["phone"], "+254711111111")
        self.assertEqual(response["user"]["role"], "admin")

        status, response = self.request(self.admin_opener, "GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertEqual(response["business_settings"]["email"], "hello@royal.example")
        self.assertEqual(response["business_settings"]["opening_time"], "10:00")
        client = response["clients"][0]
        stylist = response["stylists"][0]
        service = next(item for item in response["catalog"] if item["kind"] == "service")
        appointment_payload = {
            "client_id": client["id"],
            "stylist_id": stylist["id"],
            "service_id": service["id"],
            "date": (datetime.date.today() + datetime.timedelta(days=2)).isoformat(),
            "start_time": "09:30",
        }
        status, _ = self.request(
            self.admin_opener,
            "POST",
            "/api/appointments",
            appointment_payload,
        )
        self.assertEqual(status, 400)
        appointment_payload["start_time"] = "10:00"
        status, response = self.request(self.admin_opener, "POST", "/api/appointments", appointment_payload)
        self.assertEqual(status, 201)
        status, _ = self.request(
            self.admin_opener,
            "PATCH",
            f"/api/appointments/{response['appointment']['id']}",
            {"start_time": "09:30"},
        )
        self.assertEqual(status, 400)

        date = datetime.date.today().isoformat()
        status, response = self.request(self.admin_opener, "GET", f"/api/audit-logs?date={date}")
        self.assertEqual(status, 200)
        settings_event = next(entry for entry in response["entries"] if entry["entity_type"] == "business_settings")
        self.assertEqual(settings_event["actor_name"], "Salon Admin")
        self.assertNotIn("hello@royal.example", settings_event["summary"])

        status, response = self.request(
            self.admin_opener,
            "PATCH",
            "/api/settings/business",
            {"email": "not-an-email"},
        )
        self.assertEqual(status, 400)
        status, _ = self.request(
            self.admin_opener,
            "PATCH",
            "/api/settings/business",
            {"opening_time": "18:00", "closing_time": "10:00"},
        )
        self.assertEqual(status, 400)

    def test_ledger_report_filters_the_inclusive_date_range(self) -> None:
        start_date = datetime.date(2020, 1, 1)
        end_date = datetime.date(2020, 1, 2)
        outside_date = datetime.date(2019, 12, 31)
        conn = salon_api.get_conn()
        try:
            tickets = [
                ("range-paid", "RANGE-PAID", 1000, "M-Pesa", "Paid", start_date.isoformat()),
                ("range-void", "RANGE-VOID", 500, "Cash", "Voided", end_date.isoformat()),
                ("range-outside", "RANGE-OUTSIDE", 9000, "Card", "Paid", outside_date.isoformat()),
            ]
            for ticket_id, ticket_number, total, payment_method, status, business_date in tickets:
                conn.execute(
                    """
                    INSERT INTO tickets
                        (id, ticket_number, client_name, subtotal_ksh, discount_ksh, tax_ksh,
                         total_ksh, payment_method, tendered_ksh, change_ksh, status, created_at, business_date)
                    VALUES (?, ?, 'Test Client', ?, 0, 0, ?, ?, ?, 0, ?, ?, ?)
                    """,
                    (
                        ticket_id,
                        ticket_number,
                        total,
                        total,
                        payment_method,
                        total,
                        status,
                        business_date + "T12:00:00",
                        business_date,
                    ),
                )
            conn.execute(
                """
                INSERT INTO ticket_items
                    (id, ticket_id, catalog_item_id, item_name, kind, stylist_id, stylist_name,
                     quantity, unit_price_ksh, line_total_ksh, commission_ksh)
                VALUES ('range-item', 'range-paid', 'service-range', 'Test Service', 'service', '', 'Studio', 1, 1000, 1000, 100)
                """
            )
            conn.commit()
        finally:
            conn.close()

        status, response = self.request(
            self.admin_opener,
            "GET",
            f"/api/ledger/report?start={start_date.isoformat()}&end={end_date.isoformat()}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["analytics"]["gross_revenue_ksh"], 1000)
        self.assertEqual(response["analytics"]["settled_tickets"], 1)
        self.assertEqual(response["analytics"]["total_tickets"], 2)
        self.assertEqual(response["analytics"]["total_commissions_ksh"], 100)
        self.assertEqual({ticket["id"] for ticket in response["tickets"]}, {"range-paid", "range-void"})

        export_request = urllib.request.Request(
            self.base_url + f"/api/ledger/export?start={start_date.isoformat()}&end={end_date.isoformat()}",
            headers={"Content-Type": "application/json"},
            method="GET",
        )
        with self.admin_opener.open(export_request, timeout=5) as export_response:
            exported_csv = export_response.read().decode("utf-8")
        self.assertIn("RANGE-PAID", exported_csv)
        self.assertIn("RANGE-VOID", exported_csv)
        self.assertNotIn("RANGE-OUTSIDE", exported_csv)

        status, response = self.request(
            self.admin_opener,
            "GET",
            f"/api/ledger/report?start={end_date.isoformat()}&end={start_date.isoformat()}",
        )
        self.assertEqual(status, 400)
        self.assertIn("start date", response["error"].lower())

    def test_support_requests_are_scoped_and_admin_can_respond(self) -> None:
        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Support Staff",
                "username": "supportstaff",
                "email": "staff@example.test",
                "phone": "",
                "job_title": "Support Specialist",
                "password": "Employee!Password123",
            },
        )
        self.assertEqual(status, 201)
        self.assertTrue(response["employee"]["password_change_required"])

        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "supportstaff", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)

        status, response = self.request(employee_opener, "GET", "/api/auth/me")
        self.assertEqual(status, 403)
        self.assertTrue(response["password_change_required"])

        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/change-password",
            {"new_password": "Employee!NewPassword456"},
        )
        self.assertEqual(status, 200)

        status, response = self.request(
            employee_opener,
            "POST",
            "/api/support/requests",
            {
                "category": "Appointments",
                "priority": "high",
                "subject": "Cannot update booking",
                "message": "The appointment status does not save when I update it.",
            },
        )
        self.assertEqual(status, 201)
        request_id = response["request"]["id"]

        status, response = self.request(employee_opener, "GET", "/api/support/requests")
        self.assertEqual(status, 200)
        self.assertEqual([item["id"] for item in response["requests"]], [request_id])
        self.assertEqual(self.request(employee_opener, "GET", "/api/audit-logs")[0], 403)
        self.assertEqual(self.request(employee_opener, "GET", "/api/settings/business")[0], 403)

        status, _ = self.request(
            employee_opener,
            "PATCH",
            f"/api/support/requests/{request_id}",
            {"status": "resolved", "admin_reply": "Done"},
        )
        self.assertEqual(status, 403)

        status, response = self.request(self.admin_opener, "GET", "/api/support/requests")
        self.assertEqual(status, 200)
        self.assertEqual(response["requests"][0]["id"], request_id)
        status, response = self.request(
            self.admin_opener,
            "PATCH",
            f"/api/support/requests/{request_id}",
            {"status": "in_progress", "admin_reply": "We are looking into this."},
        )
        self.assertEqual(status, 200)
        self.assertEqual(response["request"]["status"], "in_progress")

        status, response = self.request(employee_opener, "GET", "/api/support/requests")
        self.assertEqual(status, 200)
        self.assertEqual(response["requests"][0]["admin_reply"], "We are looking into this.")

    def test_employee_sees_unassigned_clients_for_duplicate_checks(self) -> None:
        status, _ = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Client Lookup Staff",
                "username": "clientlookup",
                "email": "clientlookup@example.test",
                "job_title": "Stylist",
                "password": "Employee!Password123",
            },
        )
        self.assertEqual(status, 201)
        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "clientlookup", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/change-password",
            {"new_password": "ClientLookup!NewPassword123"},
        )
        self.assertEqual(status, 200)

        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/clients",
            {"name": "Unassigned Salon Guest", "phone": "+254700000001"},
        )
        self.assertEqual(status, 201)
        client_id = response["client"]["id"]

        for path, key in (("/api/bootstrap", "clients"), ("/api/clients", "clients")):
            status, response = self.request(employee_opener, "GET", path)
            self.assertEqual(status, 200)
            self.assertIn(client_id, {client["id"] for client in response[key]})

    def test_employee_walkin_sale_is_attributed_and_only_services_earn_points(self) -> None:
        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Walk-in Stylist",
                "username": "walkinstylist",
                "email": "walkinstylist@example.test",
                "job_title": "Stylist",
                "password": "Employee!Password123",
            },
        )
        self.assertEqual(status, 201)
        employee = response["employee"]
        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "walkinstylist", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/change-password",
            {"new_password": "WalkinStylist!NewPassword123"},
        )
        self.assertEqual(status, 200)

        status, bootstrap = self.request(self.admin_opener, "GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        assigned_stylist = next(stylist for stylist in bootstrap["stylists"] if stylist["id"] != employee["stylist_id"])
        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/clients",
            {
                "name": "Walk-in Client",
                "phone": "+254700000002",
                "preferred_stylist_id": assigned_stylist["id"],
            },
        )
        self.assertEqual(status, 201)
        client = response["client"]
        service = next(item for item in bootstrap["catalog"] if item["kind"] == "service")
        product = next(item for item in bootstrap["catalog"] if item["kind"] == "product" and item["stock_qty"] > 0)

        status, response = self.request(
            employee_opener,
            "POST",
            "/api/tickets/checkout",
            {
                "client_id": client["id"],
                "payment_method": "Cash",
                "tendered_ksh": service["price_ksh"],
                "items": [{"catalog_item_id": service["id"], "quantity": 1}],
            },
        )
        self.assertEqual(status, 201, response)
        service_ticket = response["ticket"]
        self.assertEqual(service_ticket["client_id"], client["id"])
        self.assertEqual(service_ticket["loyalty_points_earned"], 1)
        self.assertEqual(service_ticket["items"][0]["stylist_id"], employee["stylist_id"])
        self.assertEqual(service_ticket["items"][0]["stylist_name"], employee["name"])

        status, response = self.request(
            employee_opener,
            "POST",
            "/api/tickets/checkout",
            {
                "client_id": client["id"],
                "payment_method": "Cash",
                "tendered_ksh": product["price_ksh"],
                "items": [{"catalog_item_id": product["id"], "quantity": 1}],
            },
        )
        self.assertEqual(status, 201, response)
        self.assertEqual(response["ticket"]["loyalty_points_earned"], 0)

        status, response = self.request(employee_opener, "GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        updated_client = next(item for item in response["clients"] if item["id"] == client["id"])
        self.assertEqual(updated_client["loyalty_points"], 1)
        self.assertEqual(len(updated_client["loyalty_history"]), 1)
        award = updated_client["loyalty_history"][0]
        self.assertEqual(award["points_earned"], 1)
        self.assertEqual(award["services"][0]["name"], service["name"])
        self.assertEqual(award["services"][0]["stylist_name"], employee["name"])

        business_date = service_ticket["business_date"]
        status, response = self.request(
            employee_opener,
            "GET",
            f"/api/employee/earnings?start={business_date}&end={business_date}",
        )
        self.assertEqual(status, 200)
        walkin = next(ticket for ticket in response["tickets"] if ticket["id"] == service_ticket["id"])
        self.assertEqual(walkin["appointment_id"], "")
        self.assertEqual(walkin["service_quantity"], 1)

        status, response = self.request(
            employee_opener,
            "PATCH",
            f"/api/clients/{client['id']}/loyalty",
            {"points_delta": 1},
        )
        self.assertEqual(status, 400)
        self.assertIn("automatically", response["error"])

    def test_tiered_service_commissions_exclude_products_and_credit_assigned_tips(self) -> None:
        status, bootstrap = self.request(self.admin_opener, "GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        service = next(item for item in bootstrap["catalog"] if item["kind"] == "service")
        product = next(item for item in bootstrap["catalog"] if item["kind"] == "product" and item["stock_qty"] >= 2)
        initial_rates = {"amateur": 12, "advanced": 20, "pro": 35}
        status, response = self.request(
            self.admin_opener,
            "PATCH",
            f"/api/catalog/{service['id']}",
            {"commission_rates": initial_rates},
        )
        self.assertEqual(status, 200, response)
        self.assertEqual(response["item"]["commission_rates"], initial_rates)

        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Commission Stylist",
                "username": "commissionstylist",
                "email": "commissionstylist@example.test",
                "job_title": "Stylist",
                "password": "Employee!Password123",
                "commission_level": "advanced",
            },
        )
        self.assertEqual(status, 201, response)
        employee = response["employee"]
        status, profile = self.request(self.admin_opener, "GET", f"/api/employees/{employee['id']}/commissions")
        self.assertEqual(status, 200)
        self.assertEqual(profile["commission_level"], "advanced")
        status, employees = self.request(self.admin_opener, "GET", "/api/employees")
        self.assertEqual(status, 200)
        listed_employee = next(item for item in employees["employees"] if item["id"] == employee["id"])
        self.assertEqual(listed_employee["commission_level"], "advanced")

        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "commissionstylist", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/change-password",
            {"new_password": "Commission!NewPassword123"},
        )
        self.assertEqual(status, 200)

        def checkout(items: list[dict], tip_ksh: int) -> dict:
            total = sum(item["price_ksh"] for item in items) + tip_ksh
            status, result = self.request(
                employee_opener,
                "POST",
                "/api/tickets/checkout",
                {
                    "client_id": "",
                    "client_name": "Commission Test Walk-in",
                    "payment_method": "Cash",
                    "tendered_ksh": total,
                    "tip_ksh": tip_ksh,
                    "tip_stylist_id": employee["stylist_id"],
                    "items": [{"catalog_item_id": item["id"], "quantity": 1} for item in items],
                },
            )
            self.assertEqual(status, 201, result)
            return result["ticket"]

        original_ticket = checkout([service, product], 500)
        original_items = {item["kind"]: item for item in original_ticket["items"]}
        self.assertEqual(original_items["service"]["commission_ksh"], round(service["price_ksh"] * 0.20))
        self.assertEqual(original_items["product"]["commission_ksh"], 0)
        self.assertEqual(original_items["tip"]["line_total_ksh"], 500)
        self.assertEqual(original_items["tip"]["commission_ksh"], 0)
        self.assertEqual(original_items["tip"]["stylist_id"], employee["stylist_id"])

        status, response = self.request(
            self.admin_opener,
            "PATCH",
            f"/api/employees/{employee['id']}/commissions",
            {"commission_level": "pro"},
        )
        self.assertEqual(status, 200, response)
        self.assertEqual(response["commission_level"], "pro")

        updated_service = dict(service, price_ksh=service["price_ksh"] + 100)
        updated_product = dict(product, price_ksh=product["price_ksh"] + 50)
        updated_rates = {"amateur": 12, "advanced": 30, "pro": 40}
        status, _ = self.request(
            self.admin_opener,
            "PATCH",
            f"/api/catalog/{service['id']}",
            {"commission_rates": updated_rates},
        )
        self.assertEqual(status, 200)
        for item in (updated_service, updated_product):
            status, response = self.request(
                self.admin_opener,
                "PATCH",
                f"/api/catalog/{item['id']}",
                {"price_ksh": item["price_ksh"]},
            )
            self.assertEqual(status, 200, response)

        status, _ = self.request(
            self.admin_opener,
            "PATCH",
            f"/api/catalog/{product['id']}",
            {"commission_rates": {"amateur": 10, "advanced": 10, "pro": 10}},
        )
        self.assertEqual(status, 400)

        updated_ticket = checkout([updated_service, updated_product], 250)
        updated_items = {item["catalog_item_id"]: item for item in updated_ticket["items"]}
        self.assertEqual(updated_items[service["id"]]["unit_price_ksh"], updated_service["price_ksh"])
        self.assertEqual(updated_items[product["id"]]["unit_price_ksh"], updated_product["price_ksh"])
        self.assertEqual(updated_items[service["id"]]["commission_ksh"], round(updated_service["price_ksh"] * 0.40))
        self.assertEqual(updated_items[product["id"]]["commission_ksh"], 0)

        conn = salon_api.get_conn()
        try:
            stored_originals = {
                row["catalog_item_id"]: dict(row)
                for row in conn.execute(
                    "SELECT catalog_item_id, unit_price_ksh, commission_ksh FROM ticket_items WHERE ticket_id = ? AND kind != 'tip'",
                    (original_ticket["id"],),
                ).fetchall()
            }
        finally:
            conn.close()
        for item in original_items.values():
            if item["kind"] == "tip":
                continue
            catalog_id = item["catalog_item_id"]
            self.assertEqual(stored_originals[catalog_id]["unit_price_ksh"], item["unit_price_ksh"])
            self.assertEqual(stored_originals[catalog_id]["commission_ksh"], item["commission_ksh"])

        report_date = original_ticket["business_date"]
        status, earnings = self.request(
            employee_opener,
            "GET",
            f"/api/employee/earnings?start={report_date}&end={report_date}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(earnings["total_tips_ksh"], 750)
        self.assertEqual(earnings["total_earnings_ksh"], earnings["total_commission_ksh"] + 750)
        self.assertEqual(sum(ticket["tips_ksh"] for ticket in earnings["tickets"]), 750)
        status, employee_bootstrap = self.request(employee_opener, "GET", "/api/bootstrap")
        self.assertEqual(status, 200)
        self.assertEqual(employee_bootstrap["employee_dashboard"]["today_tips_ksh"], 750)
        self.assertEqual(employee_bootstrap["analytics"]["total_tips_ksh"], 0)
        status, ledger = self.request(
            self.admin_opener,
            "GET",
            f"/api/ledger/report?start={report_date}&end={report_date}",
        )
        self.assertEqual(status, 200)
        self.assertEqual(ledger["analytics"]["total_tips_ksh"], 750)
        stylist_row = next(
            row for row in ledger["analytics"]["stylist_leaderboard"]
            if row["stylist_id"] == employee["stylist_id"]
        )
        self.assertEqual(stylist_row["commission_level"], "pro")
        self.assertEqual(stylist_row["tips_ksh"], 750)

    def test_admin_can_archive_employee_without_deleting_history(self) -> None:
        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Archived Stylist",
                "username": "archivedstylist",
                "email": "archivedstylist@example.test",
                "job_title": "Stylist",
                "password": "Employee!Password123",
            },
        )
        self.assertEqual(status, 201)
        employee = response["employee"]
        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "archivedstylist", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)

        status, response = self.request(
            self.admin_opener,
            "DELETE",
            f"/api/employees/{employee['id']}",
        )
        self.assertEqual(status, 200)
        self.assertTrue(response["archived"])
        self.assertEqual(self.request(employee_opener, "GET", "/api/auth/me")[0], 401)

        status, response = self.request(self.admin_opener, "GET", "/api/employees")
        self.assertEqual(status, 200)
        self.assertNotIn(employee["id"], {item["id"] for item in response["employees"]})

        conn = salon_api.get_conn()
        try:
            archived_user = conn.execute("SELECT active, archived FROM users WHERE id = ?", (employee["id"],)).fetchone()
            stylist = conn.execute("SELECT active FROM stylists WHERE id = ?", (employee["stylist_id"],)).fetchone()
        finally:
            conn.close()
        self.assertEqual((archived_user["active"], archived_user["archived"]), (0, 1))
        self.assertEqual(stylist["active"], 0)

    def test_employee_cannot_archive_another_employee(self) -> None:
        status, response = self.request(
            self.admin_opener,
            "POST",
            "/api/employees",
            {
                "name": "Archive Target",
                "username": "archivetarget",
                "email": "archivetarget@example.test",
                "job_title": "Stylist",
                "password": "Employee!Password123",
            },
        )
        self.assertEqual(status, 201)
        employee_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            employee_opener,
            "POST",
            "/api/auth/login",
            {"username": "archivetarget", "password": "Employee!Password123", "role": "employee"},
        )
        self.assertEqual(status, 200)
        status, _ = self.request(employee_opener, "DELETE", f"/api/employees/{response['employee']['id']}")
        self.assertEqual(status, 403)

    def test_superadmin_can_permanently_delete_admin_and_revoke_access(self) -> None:
        superadmin_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, response = self.request(
            superadmin_opener,
            "POST",
            "/api/auth/setup/superadmin",
            {
                "name": "Salon Owner",
                "username": "salonowner",
                "email": "owner@example.test",
                "password": "Owner!Password123",
            },
        )
        self.assertEqual(status, 201)
        superadmin_id = response["user"]["id"]

        status, response = self.request(
            superadmin_opener,
            "POST",
            "/api/superadmin/admins",
            {
                "name": "Admin To Remove",
                "username": "removeme",
                "email": "removeme@example.test",
                "password": "Remove!Password123",
            },
        )
        self.assertEqual(status, 201)
        admin_id = response["admin"]["id"]
        admin_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            admin_opener,
            "POST",
            "/api/auth/login",
            {"username": "removeme", "password": "Remove!Password123", "role": "admin"},
        )
        self.assertEqual(status, 200)

        conn = salon_api.get_conn()
        try:
            now = datetime.datetime.now().isoformat(timespec="seconds")
            conn.execute(
                """
                INSERT INTO staff_tasks
                    (id, title, assigned_to_user_id, created_by_user_id, status, created_at, updated_at)
                VALUES ('delete-admin-task', 'Retained task', ?, ?, 'assigned', ?, ?)
                """,
                (admin_id, admin_id, now, now),
            )
            conn.commit()
        finally:
            conn.close()

        status, response = self.request(
            self.admin_opener,
            "DELETE",
            f"/api/superadmin/admins/{admin_id}",
        )
        self.assertEqual(status, 403)

        status, response = self.request(
            superadmin_opener,
            "DELETE",
            f"/api/superadmin/admins/{admin_id}",
        )
        self.assertEqual(status, 200)
        self.assertTrue(response["deleted"])
        self.assertEqual(response["id"], admin_id)
        self.assertEqual(self.request(admin_opener, "GET", "/api/auth/me")[0], 401)

        status, response = self.request(superadmin_opener, "GET", "/api/superadmin/admins")
        self.assertEqual(status, 200)
        self.assertNotIn(admin_id, {account["id"] for account in response["admins"]})

        conn = salon_api.get_conn()
        try:
            self.assertIsNone(conn.execute("SELECT id FROM users WHERE id = ?", (admin_id,)).fetchone())
            task = conn.execute(
                "SELECT assigned_to_user_id, created_by_user_id FROM staff_tasks WHERE id = 'delete-admin-task'"
            ).fetchone()
            audit = conn.execute(
                "SELECT action FROM audit_logs WHERE entity_type = 'admin_account' AND entity_id = ? AND action = 'delete'",
                (admin_id,),
            ).fetchone()
        finally:
            conn.close()
        self.assertEqual((task["assigned_to_user_id"], task["created_by_user_id"]), (superadmin_id, superadmin_id))
        self.assertEqual(audit["action"], "delete")

    def test_password_change_keeps_current_session_and_revokes_other_sessions(self) -> None:
        other_admin_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            other_admin_opener,
            "POST",
            "/api/auth/login",
            {"username": "salonadmin", "password": "Admin!Password123", "role": "admin"},
        )
        self.assertEqual(status, 200)

        status, _ = self.request(
            self.admin_opener,
            "POST",
            "/api/auth/change-password",
            {"current_password": "Admin!Password123", "new_password": "NewAdmin!Password456"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(self.request(self.admin_opener, "GET", "/api/auth/me")[0], 200)
        self.assertEqual(self.request(other_admin_opener, "GET", "/api/auth/me")[0], 401)

        old_login_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            old_login_opener,
            "POST",
            "/api/auth/login",
            {"username": "salonadmin", "password": "Admin!Password123", "role": "admin"},
        )
        self.assertEqual(status, 401)

        new_login_opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        status, _ = self.request(
            new_login_opener,
            "POST",
            "/api/auth/login",
            {"username": "salonadmin", "password": "NewAdmin!Password456", "role": "admin"},
        )
        self.assertEqual(status, 200)


if __name__ == "__main__":
    unittest.main()
