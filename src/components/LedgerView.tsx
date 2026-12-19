import { useCallback, useEffect, useState } from 'react';
import { CalendarDays, Download, Eye, Ban, X } from 'lucide-react';
import type { DailyAnalytics, PaymentMethod, Ticket } from '../types';
import { formatKsh, salonApi } from '../api/client';
import { StatusBadge } from './StatusBadge';
import { StylistAvatar } from './StylistAvatar';

interface LedgerViewProps {
  date: string;
  onVoidTicket: (ticketId: string) => Promise<void>;
}

export function LedgerView({
  date,
  onVoidTicket,
}: LedgerViewProps) {
  const [startDate, setStartDate] = useState(date);
  const [endDate, setEndDate] = useState(date);
  const [report, setReport] = useState<{ analytics: DailyAnalytics; tickets: Ticket[] } | null>(null);
  const [reportLoading, setReportLoading] = useState(true);
  const [reportError, setReportError] = useState('');
  const [inspectTicket, setInspectTicket] = useState<Ticket | null>(null);
  const [confirmVoidId, setConfirmVoidId] = useState<string>('');
  const [voiding, setVoiding] = useState(false);

  const loadReport = useCallback(async () => {
    if (!startDate || !endDate || startDate > endDate) {
      setReport(null);
      setReportError('Choose a valid date range.');
      setReportLoading(false);
      return;
    }
    setReportLoading(true);
    setReportError('');
    setReport(null);
    try {
      const result = await salonApi.ledgerReport(startDate, endDate);
      setReport({ analytics: result.analytics, tickets: result.tickets });
    } catch (cause) {
      setReport(null);
      setReportError(cause instanceof Error ? cause.message : 'Unable to load the report.');
    } finally {
      setReportLoading(false);
    }
  }, [startDate, endDate]);

  useEffect(() => {
    void loadReport();
  }, [loadReport]);

  const analytics = report?.analytics;
  const tickets = report?.tickets ?? [];
  const paymentMethods: PaymentMethod[] = ['M-Pesa', 'Card', 'Cash'];
  const maxMethodRevenue = Math.max(
    1,
    ...paymentMethods.map((m) => analytics?.payment_breakdown[m] || 0)
  );

  const handleConfirmVoid = async (ticketId: string) => {
    setVoiding(true);
    try {
      await onVoidTicket(ticketId);
      await loadReport();
      setConfirmVoidId('');
      setInspectTicket(null);
    } finally {
      setVoiding(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <p className="mb-1 text-[10px] font-bold uppercase tracking-[0.24em] text-[#2563EB]">Financial Reports</p>
          <h1 className="font-serif-editorial text-3xl font-semibold tracking-tight text-[#14213D]">
            Financial Ledger
          </h1>
          <p className="text-sm text-[#667085] mt-1">
            Sales settlement, tender reconciliation, and stylist commissions from {startDate} to {endDate}
          </p>
        </div>

        <a
          href={salonApi.exportLedgerUrl(startDate, endDate)}
          aria-disabled={!startDate || !endDate || startDate > endDate}
          download
          className={`h-11 w-full justify-center px-5 rounded-lg bg-[#071426] hover:bg-[#071426] text-white text-sm font-semibold inline-flex items-center gap-2 whitespace-nowrap shrink-0 sm:w-auto ${!startDate || !endDate || startDate > endDate ? 'pointer-events-none opacity-50' : ''}`}
        >
          <Download className="h-4 w-4" />
          Download CSV
        </a>
      </div>

      <section className="salon-card flex flex-wrap items-end justify-between gap-4 rounded-2xl p-4">
        <div>
          <h2 className="flex items-center gap-2 text-sm font-bold text-[#14213D]"><CalendarDays className="h-4 w-4 text-[#0D6EFD]" />Select report dates</h2>
          <p className="mt-1 text-xs text-[#64748B]">The selected dates are included in the report.</p>
        </div>
        <div className="grid w-full grid-cols-1 gap-3 sm:flex sm:w-auto sm:flex-wrap sm:items-end">
          <label className="text-xs font-semibold text-[#475467]">From<input type="date" value={startDate} max={endDate || undefined} onChange={(event) => setStartDate(event.target.value)} className="salon-input mt-1 block w-full px-3 text-sm sm:w-auto" /></label>
          <label className="text-xs font-semibold text-[#475467]">To<input type="date" value={endDate} min={startDate || undefined} onChange={(event) => setEndDate(event.target.value)} className="salon-input mt-1 block w-full px-3 text-sm sm:w-auto" /></label>
        </div>
      </section>

      {reportError && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">{reportError}</p>}

      {/* 4-Column KPI Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="salon-card rounded-2xl p-5">
          <p className="text-xs font-semibold text-[#667085]">Gross Settled Revenue</p>
          <p className="tabular-ksh text-2xl font-bold text-[#14213D] mt-2">
            {reportLoading ? '…' : formatKsh(analytics?.gross_revenue_ksh ?? 0)}
          </p>
        </div>
        <div className="salon-card rounded-2xl p-5">
          <p className="text-xs font-semibold text-[#667085]">Settled Tickets</p>
          <p className="tabular-ksh text-2xl font-bold text-[#14213D] mt-2">
            {reportLoading ? '…' : analytics?.settled_tickets ?? 0}
          </p>
        </div>
        <div className="salon-card rounded-2xl p-5">
          <p className="text-xs font-semibold text-[#667085]">Average Ticket</p>
          <p className="tabular-ksh text-2xl font-bold text-[#14213D] mt-2">
            {reportLoading ? '…' : formatKsh(analytics?.avg_ticket_ksh ?? 0)}
          </p>
        </div>
        <div className="salon-card rounded-2xl p-5">
          <p className="text-xs font-semibold text-[#667085]">Stylist Commissions</p>
          <p className="tabular-ksh text-2xl font-bold text-[#6D28D9] mt-2">
            {reportLoading ? '…' : formatKsh(analytics?.total_commissions_ksh ?? 0)}
          </p>
          <p className="mt-1 text-xs font-semibold text-[#667085]">
            Tips: {reportLoading ? '…' : formatKsh(analytics?.total_tips_ksh ?? 0)}
          </p>
        </div>
      </div>

      {/* Tender Mix & Stylist Commission Leaderboard */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-5 salon-card rounded-2xl p-5 space-y-4">
          <h2 className="font-serif-editorial text-xl font-semibold text-[#14213D]">
            Tender Reconciliation
          </h2>
          <div className="space-y-4">
            {paymentMethods.map((method) => {
              const amount = analytics?.payment_breakdown[method] || 0;
              const pct = Math.round((amount / maxMethodRevenue) * 100);
              return (
                <div key={method} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-[#14213D]">{method}</span>
                    <span className="tabular-ksh font-bold text-[#14213D]">
                      {formatKsh(amount)}
                    </span>
                  </div>
                  <div className="h-2.5 rounded-full bg-[#F1F4F9] overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#6D28D9] transition-all duration-300"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="lg:col-span-7 salon-card rounded-2xl p-5 space-y-4">
          <h2 className="font-serif-editorial text-xl font-semibold text-[#14213D]">
            Stylist Commission Breakdown
          </h2>
          <div className="divide-y divide-[#E1E7F0]">
            {(analytics?.stylist_leaderboard ?? []).map((row) => (
              <div
                key={row.stylist_id}
                className="py-3 first:pt-0 last:pb-0 flex items-center justify-between gap-4"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <StylistAvatar src={row.avatar_url} name={row.name} size="sm" />
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-[#14213D] truncate">
                      {row.name}
                    </p>
                    <p className="text-xs text-[#667085] tabular-ksh">
                      {row.services_count} services · <span className="capitalize">{row.commission_level}</span> level
                    </p>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <p className="tabular-ksh text-sm font-bold text-[#14213D]">
                    {formatKsh(row.revenue_ksh)}
                  </p>
                  <p className="tabular-ksh text-xs font-semibold text-[#6D28D9]">
                    Comm: {formatKsh(row.commission_ksh)}
                  </p>
                  <p className="tabular-ksh text-xs font-semibold text-[#047857]">
                    Tips: {formatKsh(row.tips_ksh)}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Tickets Table */}
      <div className="salon-card rounded-2xl overflow-hidden">
        <div className="px-5 py-4 border-b border-[#E1E7F0] flex items-center justify-between">
          <h2 className="font-serif-editorial text-xl font-semibold text-[#14213D]">
            Ticket Register
          </h2>
          <span className="text-xs font-semibold text-[#667085] tabular-ksh">
            {reportLoading ? 'Loading…' : `${tickets.length} transactions`}
          </span>
        </div>

        {reportLoading ? (
          <p className="p-10 text-center text-sm text-[#667085]">Loading report…</p>
        ) : tickets.length === 0 ? (
          <div className="p-10 text-center">
            <p className="text-sm font-semibold text-[#14213D]">No tickets found for these dates</p>
            <p className="text-xs text-[#667085] mt-1">
              Settled and voided tickets in this date range will appear here.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] text-left border-collapse">
              <thead>
                <tr className="bg-[#F4F7FC] border-b border-[#E1E7F0] text-xs font-semibold text-[#667085]">
                  <th scope="col" className="py-3 px-5">Ticket #</th>
                  <th scope="col" className="py-3 px-5">Date</th>
                  <th scope="col" className="py-3 px-5">Client</th>
                  <th scope="col" className="py-3 px-5">Tender</th>
                  <th scope="col" className="py-3 px-5">Status</th>
                  <th scope="col" className="py-3 px-5 text-right">Total</th>
                  <th scope="col" className="py-3 px-5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E1E7F0] text-sm">
                {tickets.map((tkt) => (
                  <tr key={tkt.id} className="hover:bg-[#F4F7FC] transition-colors">
                    <td className="py-3.5 px-5 font-semibold text-[#14213D] tabular-ksh whitespace-nowrap">
                      {tkt.ticket_number}
                    </td>
                    <td className="py-3.5 px-5 text-xs text-[#475467] whitespace-nowrap">
                      {tkt.business_date}
                    </td>
                    <td className="py-3.5 px-5">
                      <p className="font-semibold text-[#14213D]">{tkt.client_name}</p>
                      <p className="text-xs text-[#667085]">
                        {tkt.items.map((i) => `${i.quantity}x ${i.item_name}`).join(', ')}
                      </p>
                    </td>
                    <td className="py-3.5 px-5 text-xs font-semibold text-[#344054] whitespace-nowrap">
                      {tkt.payment_method}
                    </td>
                    <td className="py-3.5 px-5 whitespace-nowrap">
                      <StatusBadge status={tkt.status} />
                    </td>
                    <td className="py-3.5 px-5 text-right tabular-ksh font-bold text-[#14213D] whitespace-nowrap">
                      {formatKsh(tkt.total_ksh)}
                    </td>
                    <td className="py-3.5 px-5 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => setInspectTicket(tkt)}
                        className="h-9 px-3 rounded-lg border border-[#E1E7F0] bg-white hover:bg-[#F4F7FC] text-xs font-semibold text-[#14213D] inline-flex items-center gap-1.5"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Ticket Inspection & Void Modal */}
      {inspectTicket && (
        <div className="fixed inset-0 z-50 bg-[#071426]/50 flex items-center justify-center p-4">
          <div className="salon-sheet rounded-2xl w-full max-w-md p-6 space-y-5">
            <div className="flex items-start justify-between border-b border-[#E1E7F0] pb-4">
              <div>
                <div className="flex items-center gap-2.5">
                  <h3 className="font-serif-editorial text-xl font-semibold text-[#14213D]">
                    {inspectTicket.ticket_number}
                  </h3>
                  <StatusBadge status={inspectTicket.status} />
                </div>
                <p className="text-xs text-[#667085] mt-1">
                  {inspectTicket.client_name} · {inspectTicket.payment_method}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setInspectTicket(null);
                  setConfirmVoidId('');
                }}
                aria-label="Close ticket detail"
                className="h-9 w-9 rounded-lg flex items-center justify-center text-[#667085] hover:bg-[#F1F4F9]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="space-y-2 text-xs">
              {inspectTicket.items.map((it) => (
                <div key={it.id} className="flex justify-between gap-2 py-1 border-b border-[#E1E7F0]/60">
                  <div>
                    <p className="font-semibold text-[#14213D]">
                      {it.quantity}x {it.item_name}
                    </p>
                    <p className="text-[#667085]">
                      {it.stylist_name || 'Studio'} · Comm: {formatKsh(it.commission_ksh)}
                    </p>
                  </div>
                  <span className="tabular-ksh font-bold text-[#14213D]">
                    {formatKsh(it.line_total_ksh)}
                  </span>
                </div>
              ))}
            </div>

            <div className="space-y-1 text-xs pt-1">
              <div className="flex justify-between text-[#667085]">
                <span>Subtotal</span>
                <span className="tabular-ksh">{formatKsh(inspectTicket.subtotal_ksh)}</span>
              </div>
              {inspectTicket.discount_ksh > 0 && (
                <div className="flex justify-between text-[#047857]">
                  <span>Discount</span>
                  <span className="tabular-ksh">- {formatKsh(inspectTicket.discount_ksh)}</span>
                </div>
              )}
              <div className="flex justify-between text-base font-bold text-[#14213D] pt-2 border-t border-[#E1E7F0]">
                <span>Total</span>
                <span className="tabular-ksh">{formatKsh(inspectTicket.total_ksh)}</span>
              </div>
            </div>

            {inspectTicket.status === 'Paid' && (
              <div className="pt-2 border-t border-[#E1E7F0]">
                {confirmVoidId === inspectTicket.id ? (
                  <div className="space-y-2.5">
                    <p className="text-xs font-semibold text-[#B91C1C]">
                      Voiding restores retail stock and reverses client spend. Confirm?
                    </p>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => setConfirmVoidId('')}
                        className="flex-1 h-10 rounded-lg border border-[#E1E7F0] text-xs font-semibold text-[#14213D]"
                      >
                        Keep Ticket
                      </button>
                      <button
                        type="button"
                        disabled={voiding}
                        onClick={() => handleConfirmVoid(inspectTicket.id)}
                        className="flex-1 h-10 rounded-lg bg-[#EF4444] text-white text-xs font-semibold disabled:opacity-60"
                      >
                        {voiding ? 'Voiding...' : 'Confirm Void'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setConfirmVoidId(inspectTicket.id)}
                    className="w-full h-10 rounded-lg border border-[#EF4444] text-[#EF4444] text-xs font-semibold hover:bg-[#FEF2F2] inline-flex items-center justify-center gap-1.5"
                  >
                    <Ban className="h-3.5 w-3.5" />
                    Void Ticket
                  </button>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
