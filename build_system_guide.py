from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import tempfile, textwrap, math

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'Royal_Saloon_System_Guide_v1.0.docx'
NAVY = '#0A1D3A'; BLUE = '#0B5ED7'; PALE = '#EFF4FA'; TEXT = '#172B4D'; GREY = '#64748B'; GOLD = '#F6C453'; WHITE = '#FFFFFF'; GREEN = '#15956B'
tmp = Path(tempfile.mkdtemp(prefix='royal_guide_'))

def font(size, bold=False):
    paths = [r'C:\Windows\Fonts\arialbd.ttf' if bold else r'C:\Windows\Fonts\arial.ttf', r'C:\Windows\Fonts\segoeui.ttf']
    for p in paths:
        if Path(p).exists(): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def screen_base(title, section, filename, subtitle='Royal Saloon & Beauty Hub'):
    w,h=1440,850
    im=Image.new('RGB',(w,h),'#F4F7FB'); d=ImageDraw.Draw(im)
    # navigation rail
    d.rectangle((0,0,245,h), fill=NAVY)
    logo_path=ROOT/'public'/'royal-salon-logo.png'
    try:
        logo=Image.open(logo_path).convert('RGBA'); logo.thumbnail((54,54))
        im.paste(logo,(20,18),logo)
    except Exception: pass
    d.text((84,22),'ROYAL SALOON',font=font(19,True),fill=WHITE)
    d.text((84,48),'BEAUTY HUB',font=font(11,True),fill='#B9D5FF')
    nav=['Dashboard','Clients','Appointments','Sales & Payments','Inventory','Reports','Attendance','Payroll','Staff Tasks','Settings']
    y=112
    for item in nav:
        if item==section: rounded(d,(13,y-7,231,y+30),9,'#153D73')
        d.ellipse((26,y+4,39,y+17),fill=('#8EBBFF' if item==section else '#7083A0'))
        d.text((51,y),item,font=font(15,item==section),fill=('#FFFFFF' if item==section else '#C9D4E5'))
        y+=51
    # content header
    d.rectangle((245,0,w,78),fill=WHITE)
    d.line((245,77,w,77),fill='#E1E7F0',width=2)
    d.text((275,24),subtitle,font=font(14,True),fill=TEXT)
    d.text((1180,25),'STAFF WORKSPACE',font=font(12,True),fill=GREY)
    d.text((275,110),title,font=font(34,True),fill=TEXT)
    d.text((275,158),'Illustrative interface • sample data only',font=font(15),fill=GREY)
    im.save(tmp/filename,quality=92)
    return im,ImageDraw.Draw(im)

def login_screen():
    im=Image.new('RGB',(1440,850),'#0A1D3A')
    # ambient gold panels
    d=ImageDraw.Draw(im)
    for y in range(0,850,80): d.line((0,y,1440,y+20),fill='#112D52',width=1)
    rounded(d,(410,105,1030,750),28,WHITE,outline='#D9E3F0',width=2)
    lp=ROOT/'public'/'royal-salon-logo.png'
    try:
        logo=Image.open(lp).convert('RGBA'); logo.thumbnail((72,72)); im.paste(logo,(463,150),logo)
    except Exception: pass
    d=ImageDraw.Draw(im)
    d.text((550,158),'Royal Saloon',font=font(29,True),fill=TEXT)
    d.text((550,197),'STAFF WORKSPACE ACCESS',font=font(12,True),fill=GREY)
    d.text((465,285),'Sign in',font=font(33,True),fill=TEXT)
    d.text((465,337),'Sign in with your assigned username and password.',font=font(16),fill=GREY)
    d.text((465,399),'Username',font=font(15,True),fill=TEXT); rounded(d,(465,428,975,487),11,'#FFFFFF',outline='#CBD5E1',width=2); d.text((486,448),'Enter username',font=font(17),fill='#8A97A8')
    d.text((465,520),'Password',font=font(15,True),fill=TEXT); rounded(d,(465,549,975,608),11,'#FFFFFF',outline='#CBD5E1',width=2); d.text((486,568),'••••••••••••',font=font(21),fill='#475569'); d.text((935,568),'◉',font=font(20),fill=GREY)
    rounded(d,(465,649,975,708),12,BLUE); d.text((656,667),'Sign in',font=font(18,True),fill=WHITE)
    return im

def dashboard_screen():
    im,d=screen_base('Dashboard','Dashboard','dashboard.png')
    cards=[('TODAY’S SALES','KSh 00,000','+ daily total'),('APPOINTMENTS','00','scheduled today'),('ACTIVE STAFF','00','accounts on duty'),('LOW STOCK','00','items to review')]
    x=275
    for label,value,sub in cards:
        rounded(d,(x,215,x+257,345),16,WHITE,outline='#DEE6F0',width=2)
        d.text((x+18,235),label,font=font(12,True),fill=GREY); d.text((x+18,269),value,font=font(27,True),fill=TEXT); d.text((x+18,312),sub,font=font(13),fill=BLUE); x+=275
    rounded(d,(275,375,870,800),17,WHITE,outline='#DEE6F0',width=2)
    d.text((300,398),'Today at the salon',font=font(21,True),fill=TEXT)
    d.text((300,443),'Appointments and daily operations at a glance',font=font(14),fill=GREY)
    for i,(a,b,c) in enumerate([('09:00','Client appointment','Hair & styling'),('11:30','Client appointment','Colour service'),('14:00','Client appointment','Nail service'),('16:30','Client appointment','Consultation')]):
        yy=491+i*70; d.line((298,yy+53,845,yy+53),fill='#E7EDF5',width=1); d.text((302,yy),a,font=font(15,True),fill=BLUE); d.text((397,yy),b,font=font(15,True),fill=TEXT); d.text((397,yy+24),c,font=font(12),fill=GREY)
    rounded(d,(895,375,1408,800),17,WHITE,outline='#DEE6F0',width=2)
    d.text((920,398),'Quick access',font=font(21,True),fill=TEXT)
    for i,(title,desc) in enumerate([('Open appointments','Review the daily schedule'),('Record a sale','Open point of sale'),('Check inventory','Review stock levels'),('Review attendance','Open staff time records')]):
        yy=451+i*79; rounded(d,(918,yy,1382,yy+64),12,'#F5F8FC',outline='#E6ECF4'); d.text((937,yy+10),title,font=font(15,True),fill=TEXT); d.text((937,yy+34),desc,font=font(12),fill=GREY); d.text((1344,yy+18),'›',font=font(27,True),fill=BLUE)
    return im

def attendance_screen():
    im,d=screen_base('Timesheet & Attendance','Attendance','attendance.png','Royal Saloon • employee workspace')
    rounded(d,(275,215,1408,340),17,'#0B3B7A')
    d.text((306,240),'Scan the salon QR code to check in',font=font(25,True),fill=WHITE)
    d.text((306,286),'Shift start: 09:00 • East Africa Time',font=font(16),fill='#DCEBFF')
    rounded(d,(275,370,678,562),18,WHITE,outline='#DEE6F0',width=2)
    d.text((302,393),'TODAY',font=font(13,True),fill=GREY); d.text((302,431),'Clocked in',font=font(28,True),fill=TEXT); d.text((302,486),'Early 12 min',font=font(16,True),fill=GREEN)
    rounded(d,(700,370,1040,562),18,WHITE,outline='#DEE6F0',width=2)
    d.text((728,393),'START TIME',font=font(13,True),fill=GREY); d.text((728,435),'08:48',font=font(30,True),fill=TEXT)
    rounded(d,(1060,370,1408,562),18,WHITE,outline='#DEE6F0',width=2)
    d.text((1088,393),'COMPLETED HOURS',font=font(13,True),fill=GREY); d.text((1088,435),'7.50 h',font=font(30,True),fill=TEXT)
    rounded(d,(275,588,1408,790),18,WHITE,outline='#DEE6F0',width=2)
    d.text((305,611),'Your shift is in progress',font=font(20,True),fill=TEXT); d.text((305,653),'Started at 08:48 • Scan the printed salon QR to check in.',font=font(14),fill=GREY)
    rounded(d,(1122,680,1375,745),12,BLUE); d.text((1185,700),'Clock out',font=font(17,True),fill=WHITE)
    return im

def payroll_screen():
    im,d=screen_base('Commission Payroll','Payroll','payroll.png','Royal Saloon • admin workspace')
    for i,(lab,val,col) in enumerate([('COMMISSION EARNED','KSh 00,000',BLUE),('PAID TO STAFF','KSh 00,000',GREEN),('STILL OWED','KSh 00,000','#C17A00')]):
        x=275+i*380; rounded(d,(x,215,x+355,330),16,WHITE,outline='#DEE6F0',width=2); d.text((x+20,237),lab,font=font(12,True),fill=GREY); d.text((x+20,274),val,font=font(24,True),fill=col)
    rounded(d,(275,360,730,790),17,WHITE,outline='#DEE6F0',width=2); d.text((300,385),'Record a payout',font=font(21,True),fill=TEXT); d.text((300,421),'Allocated to the employee’s oldest unpaid commissions.',font=font(12),fill=GREY)
    for i,(label,placeholder) in enumerate([('Employee','Choose employee'),('Amount (KSh)','Enter amount'),('Payment method','Cash / M-Pesa / Bank')]):
        yy=475+i*83; d.text((302,yy),label,font=font(13,True),fill=TEXT); rounded(d,(302,yy+24,700,yy+67),8,WHITE,outline='#CBD5E1',width=1); d.text((316,yy+36),placeholder,font=font(13),fill='#8492A6')
    rounded(d,(302,738,700,780),9,BLUE); d.text((426,750),'Record payment',font=font(15,True),fill=WHITE)
    rounded(d,(755,360,1408,790),17,WHITE,outline='#DEE6F0',width=2); d.text((783,385),'Commission balances',font=font(21,True),fill=TEXT)
    for i,(nm,earn,paid,due) in enumerate([('Employee 01','KSh 0,000','KSh 0,000','KSh 0,000'),('Employee 02','KSh 0,000','KSh 0,000','KSh 0,000'),('Employee 03','KSh 0,000','KSh 0,000','KSh 0,000')]):
        yy=446+i*89; d.line((780,yy+72,1383,yy+72),fill='#E7EDF5'); d.text((784,yy),nm,font=font(15,True),fill=TEXT); d.text((784,yy+29),f'Earned {earn}   •   Paid {paid}   •   Due {due}',font=font(12),fill=GREY)
    return im

def save_qr_illustration():
    im=Image.new('RGB',(500,500),'white'); d=ImageDraw.Draw(im)
    # purely illustrative QR-style blocks, not a usable attendance token
    cell=18; ox=61; oy=48
    for y in range(21):
        for x in range(21):
            in_finder=any((x0<=x<x0+7 and y0<=y<y0+7) for x0,y0 in [(0,0),(14,0),(0,14)])
            if in_finder:
                x0=0 if x<7 else 14 if x>13 else 0; y0=0 if y<7 else 14 if y>13 else 0
                edge=x in (x0,x0+6) or y in (y0,y0+6); center=x0+2<=x<=x0+4 and y0+2<=y<=y0+4
                fill=NAVY if edge or center else WHITE
            else: fill=NAVY if ((x*17+y*31+x*y*7)%11<5) else WHITE
            if fill!=WHITE: d.rectangle((ox+x*cell,oy+y*cell,ox+(x+1)*cell-2,oy+(y+1)*cell-2),fill=fill)
    d.text((88,440),'ILLUSTRATION ONLY • NOT A LIVE ATTENDANCE QR',font=font(13,True),fill='#A43D37')
    im.save(tmp/'qr_illustration.png')

def shade(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill.lstrip('#')); tcPr.append(shd)

def set_cell_text(cell, text, color='172B4D', bold=False, size=10):
    cell.text=''; p=cell.paragraphs[0]; p.paragraph_format.space_after=Pt(2)
    r=p.add_run(text); r.bold=bold; r.font.name='Aptos'; r.font.size=Pt(size); r.font.color.rgb=RGBColor.from_string(color)

def set_repeat_table_header(row):
    trPr=row._tr.get_or_add_trPr(); tblHeader=OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'),'true'); trPr.append(tblHeader)

def add_page_num(paragraph):
    run=paragraph.add_run(); fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); run._r.addnext(fld)

def setup_doc():
    doc=Document(); sec=doc.sections[0]
    sec.top_margin=Inches(.65); sec.bottom_margin=Inches(.62); sec.left_margin=Inches(.75); sec.right_margin=Inches(.75)
    styles=doc.styles
    for sname,size,col in [('Normal',10,'344054'),('Title',34,NAVY),('Heading 1',23,NAVY),('Heading 2',15,BLUE),('Heading 3',11,TEXT)]:
        st=styles[sname]; st.font.name='Aptos'; st.font.size=Pt(size); st.font.color.rgb=RGBColor.from_string(col.lstrip('#')); st.font.bold=sname!='Normal'
        if sname=='Normal': st.paragraph_format.space_after=Pt(6)
    header=sec.header.paragraphs[0]; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    r=header.add_run('ROYAL SALOON  /  SYSTEM GUIDE  /  VERSION 1.0'); r.font.name='Aptos'; r.font.size=Pt(8); r.font.bold=True; r.font.color.rgb=RGBColor.from_string('64748B')
    footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    fr=footer.add_run('ROYAL SALOON & BEAUTY HUB  •  PRESENTATION GUIDE     |     '); fr.font.size=Pt(8); fr.font.color.rgb=RGBColor.from_string('64748B'); add_page_num(footer)
    return doc

def p(doc,text='',bold_prefix=None,style=None):
    para=doc.add_paragraph(style=style)
    if bold_prefix and text.startswith(bold_prefix):
        para.add_run(bold_prefix).bold=True; para.add_run(text[len(bold_prefix):])
    else: para.add_run(text)
    return para

def bullet(doc,text,level=0):
    para=doc.add_paragraph(style='List Bullet' if level==0 else 'List Bullet 2'); para.paragraph_format.space_after=Pt(3); para.add_run(text); return para

def numbered(doc,text):
    para=doc.add_paragraph(style='List Number'); para.paragraph_format.space_after=Pt(4); para.add_run(text); return para

def heading(doc,text,level=1): doc.add_heading(text,level=level)

def callout(doc,title,body,color='EAF2FF'):
    table=doc.add_table(rows=1,cols=1); table.autofit=True; c=table.cell(0,0); shade(c,color); c.margin_top=100
    c.text=''; a=c.paragraphs[0]; a.paragraph_format.space_after=Pt(3); r=a.add_run(title); r.bold=True; r.font.color.rgb=RGBColor.from_string('0B5ED7'); r.font.size=Pt(10)
    b=c.add_paragraph(body); b.paragraph_format.space_after=Pt(1); b.paragraph_format.line_spacing=1.08
    return table

def add_image(doc,path,width=6.7):
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after=Pt(2); para.add_run().add_picture(str(path),width=Inches(width)); return para

def caption(doc,text):
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after=Pt(8)
    r=para.add_run(text); r.italic=True; r.font.size=Pt(8); r.font.color.rgb=RGBColor.from_string('64748B')

def table(doc,headers,rows,widths=None):
    t=doc.add_table(rows=1,cols=len(headers)); t.style='Table Grid'; t.autofit=True
    for i,h in enumerate(headers): shade(t.rows[0].cells[i],'0A1D3A'); set_cell_text(t.rows[0].cells[i],h,'FFFFFF',True,9)
    set_repeat_table_header(t.rows[0])
    for n,row in enumerate(rows):
        cells=t.add_row().cells
        for i,val in enumerate(row):
            shade(cells[i], 'F3F6FA' if n%2==0 else 'FFFFFF'); set_cell_text(cells[i],str(val),'172B4D',False,9)
    return t

def main():
    # Create the presentation visuals.
    login=login_screen(); login.save(tmp/'login.png')
    dash=dashboard_screen(); dash.save(tmp/'dashboard.png')
    attendance=attendance_screen(); attendance.save(tmp/'attendance.png')
    payroll=payroll_screen(); payroll.save(tmp/'payroll.png')
    save_qr_illustration()
    doc=setup_doc()

    # Cover page
    cover=doc.add_paragraph(); cover.alignment=WD_ALIGN_PARAGRAPH.CENTER; cover.paragraph_format.space_before=Pt(45)
    logo=ROOT/'public'/'royal-salon-logo.png'
    if logo.exists(): cover.add_run().add_picture(str(logo),width=Inches(1.2))
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_before=Pt(25)
    r=para.add_run('ROYAL SALOON'); r.bold=True; r.font.size=Pt(16); r.font.color.rgb=RGBColor.from_string('0B5ED7')
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_before=Pt(5)
    r=para.add_run('SYSTEM GUIDE'); r.bold=True; r.font.name='Aptos Display'; r.font.size=Pt(36); r.font.color.rgb=RGBColor.from_string('0A1D3A')
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=para.add_run('A presentation companion for the salon operations platform'); r.font.size=Pt(16); r.font.color.rgb=RGBColor.from_string('475569')
    doc.add_paragraph('')
    add_image(doc,tmp/'dashboard.png',6.7)
    caption(doc,'Representative interface illustration • Version 1.0 • prepared November 2026')
    callout(doc,'PRESENTATION PURPOSE','Use this guide to explain who uses the platform, how a salon workday moves through it, and how management keeps daily operations in one place.')
    p(doc,'Prepared for: Royal Saloon & Beauty Hub team and stakeholders')
    doc.add_page_break()

    heading(doc,'1. The system at a glance')
    p(doc,'Royal Saloon & Beauty Hub is a browser-based salon operations platform for coordinating staff, appointments, services, products, sales, attendance and day-to-day reporting. It is designed to be used from a computer, tablet or phone.')
    heading(doc,'What the platform brings together',2)
    table(doc,['Area','What it supports'],[
        ('People','Staff accounts, role-based workspaces, employee profiles and account recovery.'),
        ('Salon operations','Appointments, client records, service and product catalogue, point of sale and inventory.'),
        ('Staff operations','QR attendance, timesheets, commission summaries, tasks, announcements and training.'),
        ('Management','Expenses, business settings, activity logs, support, backup tools and system diagnostics.')])
    heading(doc,'How work flows',2)
    # Use a simple editable flow table as a visual.
    flow=doc.add_table(rows=1,cols=4); flow.style='Table Grid'
    for i,(a,b) in enumerate([('PLAN','Bookings & roster'),('SERVE','Appointment & service'),('RECORD','Sale, payment & stock'),('REVIEW','Reports & follow-up')]):
        c=flow.cell(0,i); shade(c,['EAF2FF','EAF2FF','EAF2FF','EAF2FF'][i]); set_cell_text(c,a,'0B5ED7',True,10); c.add_paragraph(b)
    p(doc,'A practical presentation theme: the same workday connects the front desk, service team and management, so information is recorded once and can be reviewed from the right workspace.')
    callout(doc,'VERSION LABEL','This guide describes Version 1.0. Future enhancements can be identified as Version 1.1, following the project’s versioning plan.','FFF7E5')
    doc.add_page_break()

    heading(doc,'2. Accounts, sign-in and roles')
    p(doc,'Staff sign in on one unified screen using the username and password assigned when their account is created. The login page does not ask a person to choose their role. After authentication, the platform uses the account’s assigned role to open the matching workspace.')
    add_image(doc,tmp/'login.png',6.65); caption(doc,'Illustrative sign-in screen; no real usernames or passwords are shown.')
    heading(doc,'Role overview',2)
    table(doc,['Role','Primary purpose','Typical access'],[
        ('Superadmin','Oversee the salon system and admin accounts.','System diagnostics, admin account management and the admin workspace.'),
        ('Admin','Manage salon operations and staff.','Employees, appointments, sales, stock, attendance, payroll, expenses, reports and settings.'),
        ('Employee','Complete assigned daily work.','Personal dashboard, own appointments, attendance, tasks, profile, support and permitted operations pages.')])
    callout(doc,'FIRST SIGN-IN','A staff account created with a temporary password can be required to set a new password before entering the workspace. The employee then continues in the same signed-in session.')
    p(doc,'Password recovery is available from the sign-in screen when recovery email delivery is configured. A superadmin can also issue a staff password reset from account management; the user receives temporary login credentials and is prompted to replace the temporary password after signing in.')
    doc.add_page_break()

    heading(doc,'3. The admin and superadmin workspace')
    p(doc,'The admin dashboard gives managers a starting point for the day. Navigation opens dedicated pages for common operations, while role checks keep account-management tools in the appropriate workspace.')
    add_image(doc,tmp/'dashboard.png',6.75); caption(doc,'Representative admin dashboard; figures and appointments are illustrative placeholders.')
    heading(doc,'Managing staff',2)
    numbered(doc,'Open Employees and choose Add employee.')
    numbered(doc,'Enter the staff member’s name, role or position, username, work email, phone and temporary password; add a photo if available.')
    numbered(doc,'Save the account. The new employee appears in the staff list and can be assigned to a stylist profile.')
    numbered(doc,'Share temporary credentials securely. On first sign-in, the employee sets a personal password when prompted.')
    p(doc,'The superadmin workspace adds system health checks, staff account troubleshooting and admin-account management. Password resets and account activation are intended for authorized management users.')
    heading(doc,'Useful management pages',2)
    bullet(doc,'Appointments: review and manage the booking schedule.')
    bullet(doc,'Services & Products: maintain the service and retail catalogue.')
    bullet(doc,'Inventory: review on-hand quantities and stock reports.')
    bullet(doc,'Commission Payroll: review earned, paid and outstanding commission, and record payouts.')
    bullet(doc,'Settings, logs and support: manage business details and review operational issues.')
    doc.add_page_break()

    heading(doc,'4. From appointment to checkout')
    p(doc,'A typical service journey starts with the schedule and ends with a recorded sale. Connecting the appointment, selected services, assigned staff member and payment helps the salon keep a consistent record of the visit.')
    table(doc,['Step','What the team does','What gets recorded'],[
        ('1. Schedule','Create or update the booking and assign a stylist.','Client, service, time, staff member and booking status.'),
        ('2. Prepare','Open the appointment and confirm the requested service.','Current appointment and client details.'),
        ('3. Checkout','Select services or products, quantities, staff and payment method.','Ticket totals, discount/tip where used, payment method and transaction details.'),
        ('4. Review','Use reports and payroll pages to review activity.','Sales totals and commission data derived from completed paid tickets.')])
    heading(doc,'Point of sale talking points',2)
    bullet(doc,'The catalogue separates salon services and products so staff can build the ticket from the items actually provided.')
    bullet(doc,'The checkout captures payment method and transaction reference where applicable; a receipt or ticket record can be reviewed after checkout.')
    bullet(doc,'Product sales affect recorded inventory, helping managers follow stock movement.')
    bullet(doc,'Commission amounts connect eligible paid service items to staff payroll balances.')
    callout(doc,'PRESENTATION DEMO','For a live demonstration, use a prepared demo client and a low-value sample transaction. Avoid entering real customer information on a demo environment.','FFF7E5')
    heading(doc,'Suggested narration',2)
    p(doc,'“The schedule tells the team what is coming next. At checkout, the service and products are recorded against the visit, payment is captured, and the resulting sales and commission information becomes available for management review.”')
    doc.add_page_break()

    heading(doc,'5. Staff attendance with a physical QR code')
    p(doc,'Management opens Staff Attendance to display the salon’s attendance QR code. The code can be downloaded or printed and placed at the salon. An employee opens Attendance in their workspace, grants camera permission and scans the physical code to record a check-in. At the end of the shift, the employee records a clock-out.')
    add_image(doc,tmp/'attendance.png',6.75); caption(doc,'Illustrative employee attendance screen. The displayed times are examples only.')
    heading(doc,'Attendance flow',2)
    table(doc,['Who','Action','Result'],[
        ('Admin','Open Staff Attendance and print or display the attendance QR.','A physical check-in point is available at the salon.'),
        ('Employee','Open Attendance, allow camera access, then scan the code.','The employee’s check-in time is saved for the workday.'),
        ('Employee','Clock out at the end of the shift.','The day’s shift duration is completed.'),
        ('Manager','Review the attendance page and records.','Daily attendance and shift records can be reviewed.')])
    add_image(doc,tmp/'qr_illustration.png',2.45); caption(doc,'Illustrative placeholder QR graphic only. Use the live code inside the authenticated admin attendance page.')
    p(doc,'Arrival status compares the recorded check-in with the salon opening time (09:00 by default). A check-in before the opening time is labeled early, at the opening time is on time, and after it is late. The employee page shows the check-in time and early/late difference in hours and minutes.')
    callout(doc,'QR SECURITY','The QR picture in this guide is deliberately not a working attendance code. Download or print the current live QR from the authenticated admin/superadmin Attendance page. Do not publish a live code in presentation materials.')
    doc.add_page_break()

    heading(doc,'6. Inventory, expenses and payroll')
    heading(doc,'Inventory',2)
    p(doc,'The catalogue and inventory pages help the team maintain salon products and stock quantities. Managers can record stock counts or reports and monitor products that need attention. Stock changes associated with product sales are reflected in the inventory record.')
    bullet(doc,'Add catalogue products with the relevant product details and starting quantity.')
    bullet(doc,'Use inventory views and reports to find low stock and follow up on replenishment.')
    bullet(doc,'Keep stock updates timely so the point of sale reflects what is available.')
    heading(doc,'Expenses',2)
    p(doc,'The Expenses page records a category, optional description, amount and date. Examples include utilities, water and product purchases. The expense register helps management review the business costs recorded in the system.')
    heading(doc,'Commission payroll',2)
    add_image(doc,tmp/'payroll.png',6.65); caption(doc,'Representative payroll screen; names and values are demonstration placeholders.')
    p(doc,'The payroll view summarizes eligible commission earned from paid service items, payments already recorded and the remaining balance. A manager selects an employee, enters a payout amount and payment method, then records the payment. Payouts are allocated against that employee’s oldest outstanding commission items.')
    callout(doc,'PRESENTATION TIP','Describe the payroll view as a commission tracking aid. Confirm the salon’s policies and reconcile payout records with the actual payment evidence used by the business.','FFF7E5')
    doc.add_page_break()

    heading(doc,'7. Employee workspace')
    p(doc,'The employee workspace is centered on a staff member’s daily work. It provides shortcuts to personal appointments, attendance, tasks, profile, support and other enabled operations pages.')
    heading(doc,'A staff member’s usual day',2)
    numbered(doc,'Sign in with the assigned username and password; complete a required first-login password change if prompted.')
    numbered(doc,'Review the personal dashboard, upcoming appointments and assigned tasks.')
    numbered(doc,'Scan the printed salon QR to check in and review the recorded time and early/late status.')
    numbered(doc,'Open the client or appointment details needed for the service, then record permitted operational work.')
    numbered(doc,'Clock out at the end of the shift and review the attendance history or earnings information available to the account.')
    heading(doc,'Employee-facing tools',2)
    table(doc,['Tool','Why staff use it'],[
        ('My Appointments','See assigned bookings and service details.'),
        ('Attendance','Scan the physical QR code, review today’s time and clock out.'),
        ('My Tasks','Track assigned work and update task progress.'),
        ('My Earnings','Review commission/earnings information available to the staff account.'),
        ('Profile & Support','Maintain contact details and ask for help.')])
    callout(doc,'ROLE AWARENESS','The pages visible to a signed-in employee depend on the account’s assigned permissions. Administrator and superadmin actions should be demonstrated with a management account.')
    doc.add_page_break()

    heading(doc,'8. Access, privacy and reliable operation')
    heading(doc,'Access and account safety',2)
    bullet(doc,'Each person should use an individually assigned account; credentials should not be shared between staff.')
    bullet(doc,'Role-based workspace navigation helps each user reach the pages intended for their role. The server also checks the signed-in account for protected operations.')
    bullet(doc,'Use temporary passwords only to hand over a new or reset account, then require the user to choose a private password.')
    bullet(doc,'Use logout on shared devices and avoid saving staff credentials in a public browser.')
    heading(doc,'Session and PWA behavior',2)
    p(doc,'The application can be installed as a Progressive Web App (PWA) on compatible devices. The installed icon launches the web application; an existing signed-in session can be restored by the browser while it remains valid. If the session has ended, sign in again. Direct role-specific links should still be checked against the authenticated account.')
    heading(doc,'Before using the system',2)
    bullet(doc,'Confirm the business opening time and contact details in Settings.')
    bullet(doc,'Check that active employees are linked to their correct stylist profiles.')
    bullet(doc,'Print the current attendance QR from the authorized management account.')
    bullet(doc,'Verify database, backup and email-recovery configuration with the system administrator.')
    heading(doc,'Operational note',2)
    p(doc,'This guide documents the application workflows represented in Version 1.0. Database security policies and deployment settings are environment-specific; the deployment owner should verify production access controls, backup readiness and recovery-email delivery before relying on them operationally.')
    doc.add_page_break()

    heading(doc,'9. Presentation plan and speaker notes')
    table(doc,['Time','Presentation segment','Key message'],[
        ('0:00–0:30','Introduce the platform','One workspace for the salon’s daily operations.'),
        ('0:30–1:15','Show sign-in and roles','The account’s assigned role controls where a user lands.'),
        ('1:15–2:15','Walk through appointments and checkout','A booked service connects to a ticket, payment and follow-up records.'),
        ('2:15–3:00','Show staff and attendance','Management creates accounts; employees scan the salon QR and review time records.'),
        ('3:00–4:00','Show stock, expenses and payroll','Managers can review resources, recorded costs and commission payouts.'),
        ('4:00–4:30','Close with controls and value','Role-based access, session handling and centralized records support accountable operations.')])
    heading(doc,'Opening',2)
    p(doc,'“This is Version 1.0 of the Royal Saloon & Beauty Hub system. It brings the salon’s appointments, staff operations, sales, products and management records into one connected workspace.”')
    heading(doc,'Closing',2)
    p(doc,'“The value is in the connected workflow: staff know what to do, the salon records what happened, and management has a clearer view of service delivery and daily operations.”')
    heading(doc,'Questions you may be asked',2)
    table(doc,['Question','Suggested answer'],[
        ('Can every staff member see management pages?','No. The workspace is role-aware, and protected server operations check the authenticated role.'),
        ('How does attendance work?','Management prints the live attendance QR; an employee scans it in the Attendance page, then clocks out at shift end.'),
        ('What happens when a password is reset?','The user signs in with temporary credentials and changes the password when prompted.'),
        ('Is this guide showing live salon figures?','No. Illustrative screens use placeholder names and numbers; use the live app for an authorized demonstration.')])
    callout(doc,'DEMO CHECKLIST','Before presenting: sign in with the correct demo role; check network access; keep real client details and passwords off screen; use the current QR only inside the salon; and confirm the demo environment is safe for sample data.','FFF7E5')
    doc.save(OUT)
    print(OUT)

if __name__=='__main__': main()
