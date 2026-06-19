"""Excel hisobot generatsiyasi - Professional versiya"""
import os
from datetime import date, datetime, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter

from config import KUN_NOMLARI, OQUV_KUNLARI, OY_NOMLARI
from database import get_group_students, get_attendance_range, get_attendance_by_date, get_group_by_id

REPORTS_DIR = "reports"

# ===================== STILLAR =====================
BLUE_FILL   = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
GREEN_FILL  = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
RED_FILL    = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")
GRAY_FILL   = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
YELLOW_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")

WHITE_BOLD  = Font(bold=True, color="FFFFFF", size=11)
BLACK_BOLD  = Font(bold=True, color="000000", size=11)
GREEN_BOLD  = Font(bold=True, color="375623", size=10)
RED_BOLD    = Font(bold=True, color="9C0006", size=10)
BLUE_FONT   = Font(bold=True, color="1F4E79", size=10)

CENTER = Alignment(horizontal='center', vertical='center', wrap_text=True)
LEFT   = Alignment(horizontal='left',   vertical='center')

THIN_BORDER = Border(
    left=Side(style='thin'),   right=Side(style='thin'),
    top=Side(style='thin'),    bottom=Side(style='thin')
)
MEDIUM_BORDER = Border(
    left=Side(style='medium'), right=Side(style='medium'),
    top=Side(style='medium'),  bottom=Side(style='medium')
)


def ensure_reports_dir():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def apply_header(ws, row: int, cols: int):
    for col in range(1, cols + 1):
        c = ws.cell(row=row, column=col)
        c.fill   = BLUE_FILL
        c.font   = WHITE_BOLD
        c.alignment = CENTER
        c.border = THIN_BORDER


def apply_data_row(ws, row: int, cols: int, zebra: bool = False):
    fill = GRAY_FILL if zebra else None
    for col in range(1, cols + 1):
        c = ws.cell(row=row, column=col)
        c.border = THIN_BORDER
        c.alignment = CENTER if col != 2 else LEFT
        if fill:
            c.fill = fill


def set_title(ws, text: str, cols: int, row: int = 1):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=cols)
    c = ws.cell(row=row, column=1)
    c.value     = text
    c.font      = Font(bold=True, size=14, color="1F4E79")
    c.alignment = CENTER
    c.fill      = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
    c.border    = MEDIUM_BORDER


# ===================== KUNLIK =====================
def generate_daily_excel(date_str: str, group_id: int) -> str:
    ensure_reports_dir()
    group    = get_group_by_id(group_id)
    students = get_group_students(group_id)
    records  = get_attendance_by_date(date_str, group_id)

    att_map = {r["student_id"]: {"status": r["status"], "reason": r["reason"] or ""} for r in records}

    wb = Workbook()
    ws = wb.active
    ws.title = "Kunlik davomat"

    cols = 5
    set_title(ws, f"{group['name']} — Kunlik davomat | {date_str}", cols, row=1)

    ws.merge_cells("A2:E2")
    ws["A2"] = f"Kurator: {group['kurator_name']}  |  Sardor: {group['sardar_name'] or '—'}"
    ws["A2"].font = Font(italic=True, size=10, color="595959")
    ws["A2"].alignment = CENTER

    headers = ["#", "F.I.O", "Holat", "Sabab", "Izoh"]
    for i, h in enumerate(headers, 1):
        ws.cell(row=3, column=i, value=h)
    apply_header(ws, 3, cols)

    keldi = kelmadi = sababli = 0
    for idx, st in enumerate(students, 1):
        row = idx + 3
        att = att_map.get(st["id"], {"status": "—", "reason": ""})
        status = att["status"]
        reason = att["reason"]

        if status == "+":
            display, note, keldi = "✅ Keldi", "", keldi + 1
        elif status == "-":
            display, note, kelmadi = "❌ Kelmadi", reason, kelmadi + 1
        elif status == "s":
            display, note, sababli = "📝 Sababli", reason, sababli + 1
        else:
            display, note = "—", ""

        ws.cell(row=row, column=1, value=idx)
        ws.cell(row=row, column=2, value=st["full_name"])
        ws.cell(row=row, column=3, value=display)
        ws.cell(row=row, column=4, value=note)
        ws.cell(row=row, column=5, value="")
        apply_data_row(ws, row, cols, zebra=(idx % 2 == 0))

        # Rang
        c3 = ws.cell(row=row, column=3)
        if status == "+":
            c3.fill = GREEN_FILL; c3.font = GREEN_BOLD
        elif status == "-":
            c3.fill = RED_FILL;   c3.font = RED_BOLD
        elif status == "s":
            c3.fill = YELLOW_FILL; c3.font = BLUE_FONT

    # Statistika
    sr = len(students) + 5
    ws.merge_cells(f"A{sr}:B{sr}")
    ws.cell(row=sr, column=1, value="📊 STATISTIKA").font = BLACK_BOLD
    ws.cell(row=sr, column=1).alignment = LEFT

    data = [
        ("Jami o'quvchilar:", len(students), "000000"),
        ("✅ Keldi:",   keldi,   "375623"),
        ("❌ Kelmadi:", kelmadi, "9C0006"),
        ("📝 Sababli:", sababli, "7030A0"),
    ]
    for i, (label, val, color) in enumerate(data):
        r = sr + 1 + i
        ws.cell(row=r, column=1, value=label).font = Font(bold=True, size=10, color=color)
        ws.cell(row=r, column=2, value=val).font    = Font(bold=True, size=11, color=color)
        ws.cell(row=r, column=1).alignment = LEFT

    ws.column_dimensions['A'].width = 5
    ws.column_dimensions['B'].width = 32
    ws.column_dimensions['C'].width = 14
    ws.column_dimensions['D'].width = 30
    ws.column_dimensions['E'].width = 15
    ws.row_dimensions[1].height = 30
    ws.row_dimensions[3].height = 25

    fp = os.path.join(REPORTS_DIR, f"kunlik_{group_id}_{date_str}.xlsx")
    wb.save(fp)
    return fp


# ===================== HAFTALIK =====================
def generate_weekly_excel(start_str: str, end_str: str, group_id: int) -> str:
    ensure_reports_dir()
    group    = get_group_by_id(group_id)
    students = get_group_students(group_id)
    records  = get_attendance_range(start_str, end_str, group_id)

    start = datetime.strptime(start_str, "%Y-%m-%d").date()
    end   = datetime.strptime(end_str,   "%Y-%m-%d").date()

    dates = []
    cur = start
    while cur <= end:
        if cur.weekday() in OQUV_KUNLARI:
            dates.append(cur)
        cur += timedelta(days=1)

    att_map = {}
    for r in records:
        att_map.setdefault(r["student_id"], {})[r["date"]] = {
            "status": r["status"], "reason": r["reason"] or ""
        }

    wb = Workbook()
    ws = wb.active
    ws.title = "Haftalik davomat"

    total_cols = 2 + len(dates) + 3  # #, FIO, kunlar, +, -, s

    set_title(ws, f"{group['name']} — Haftalik davomat | {start_str} — {end_str}", total_cols, 1)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=total_cols)
    ws["A2"] = f"Kurator: {group['kurator_name']}  |  Sardor: {group['sardar_name'] or '—'}"
    ws["A2"].font = Font(italic=True, size=10, color="595959")
    ws["A2"].alignment = CENTER

    # Sarlavhalar
    ws.cell(row=3, column=1, value="#")
    ws.cell(row=3, column=2, value="F.I.O")
    for ci, d in enumerate(dates, 3):
        ws.cell(row=3, column=ci, value=f"{d.strftime('%d.%m')}\n{KUN_NOMLARI[d.weekday()][:3]}")
    ws.cell(row=3, column=len(dates)+3, value="✅")
    ws.cell(row=3, column=len(dates)+4, value="❌")
    ws.cell(row=3, column=len(dates)+5, value="📝")
    apply_header(ws, 3, total_cols)
    ws.row_dimensions[3].height = 35

    for idx, st in enumerate(students, 1):
        row = idx + 3
        ws.cell(row=row, column=1, value=idx)
        ws.cell(row=row, column=2, value=st["full_name"])
        plus = minus = excuse = 0

        for ci, d in enumerate(dates, 3):
            dk  = d.strftime("%Y-%m-%d")
            att = att_map.get(st["id"], {}).get(dk)
            if att:
                s = att["status"]
                if s == "+":
                    ws.cell(row=row, column=ci, value="+")
                    ws.cell(row=row, column=ci).font = GREEN_BOLD
                    ws.cell(row=row, column=ci).fill = GREEN_FILL
                    plus += 1
                elif s == "-":
                    ws.cell(row=row, column=ci, value="-")
                    ws.cell(row=row, column=ci).font = RED_BOLD
                    ws.cell(row=row, column=ci).fill = RED_FILL
                    minus += 1
                elif s == "s":
                    ws.cell(row=row, column=ci, value="S")
                    ws.cell(row=row, column=ci).font = BLUE_FONT
                    ws.cell(row=row, column=ci).fill = YELLOW_FILL
                    excuse += 1
            else:
                ws.cell(row=row, column=ci, value="")

        ws.cell(row=row, column=len(dates)+3, value=plus).font  = GREEN_BOLD
        ws.cell(row=row, column=len(dates)+4, value=minus).font = RED_BOLD
        ws.cell(row=row, column=len(dates)+5, value=excuse).font = BLUE_FONT
        apply_data_row(ws, row, total_cols, zebra=(idx % 2 == 0))

    # Kunlik jami qatori
    jr = len(students) + 4
    ws.cell(row=jr, column=2, value="Kunlik kelganlar:").font = BLACK_BOLD
    for ci, d in enumerate(dates, 3):
        dk  = d.strftime("%Y-%m-%d")
        cnt = sum(1 for s in students if att_map.get(s["id"], {}).get(dk, {}).get("status") == "+")
        c = ws.cell(row=jr, column=ci, value=cnt)
        c.font = GREEN_BOLD; c.alignment = CENTER; c.border = THIN_BORDER

    ws.column_dimensions['A'].width = 4
    ws.column_dimensions['B'].width = 28
    for ci in range(3, total_cols + 1):
        ws.column_dimensions[get_column_letter(ci)].width = 8

    fp = os.path.join(REPORTS_DIR, f"haftalik_{group_id}_{start_str}_{end_str}.xlsx")
    wb.save(fp)
    return fp


# ===================== OYLIK =====================
def generate_monthly_excel(year: int, month: int, group_id: int) -> str:
    ensure_reports_dir()
    group    = get_group_by_id(group_id)
    students = get_group_students(group_id)

    start = date(year, month, 1)
    end   = date(year, month + 1, 1) - timedelta(days=1) if month < 12 else date(year, 12, 31)
    records = get_attendance_range(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"), group_id)

    dates = []
    cur = start
    while cur <= end:
        if cur.weekday() in OQUV_KUNLARI:
            dates.append(cur)
        cur += timedelta(days=1)

    att_map = {}
    for r in records:
        att_map.setdefault(r["student_id"], {})[r["date"]] = {
            "status": r["status"], "reason": r["reason"] or ""
        }

    wb  = Workbook()
    ws  = wb.active
    ws.title = OY_NOMLARI[month-1]

    total_cols = 2 + len(dates) + 3

    set_title(ws, f"{group['name']} — {OY_NOMLARI[month-1]} {year} | Oylik davomat", total_cols, 1)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=total_cols)
    ws["A2"] = f"Kurator: {group['kurator_name']}  |  Sardor: {group['sardar_name'] or '—'}  |  O'quv kunlari: {len(dates)}"
    ws["A2"].font = Font(italic=True, size=10, color="595959")
    ws["A2"].alignment = CENTER

    ws.cell(row=3, column=1, value="#")
    ws.cell(row=3, column=2, value="F.I.O")
    for ci, d in enumerate(dates, 3):
        ws.cell(row=3, column=ci, value=d.day)
    ws.cell(row=3, column=len(dates)+3, value="✅")
    ws.cell(row=3, column=len(dates)+4, value="❌")
    ws.cell(row=3, column=len(dates)+5, value="📝")
    apply_header(ws, 3, total_cols)
    ws.row_dimensions[3].height = 25

    for idx, st in enumerate(students, 1):
        row  = idx + 3
        plus = minus = excuse = 0
        ws.cell(row=row, column=1, value=idx)
        ws.cell(row=row, column=2, value=st["full_name"])

        for ci, d in enumerate(dates, 3):
            dk  = d.strftime("%Y-%m-%d")
            att = att_map.get(st["id"], {}).get(dk)
            if att:
                s = att["status"]
                if s == "+":
                    ws.cell(row=row, column=ci, value="+").font = GREEN_BOLD
                    ws.cell(row=row, column=ci).fill = GREEN_FILL
                    plus += 1
                elif s == "-":
                    ws.cell(row=row, column=ci, value="-").font = RED_BOLD
                    ws.cell(row=row, column=ci).fill = RED_FILL
                    minus += 1
                elif s == "s":
                    ws.cell(row=row, column=ci, value="S").font = BLUE_FONT
                    ws.cell(row=row, column=ci).fill = YELLOW_FILL
                    excuse += 1

        ws.cell(row=row, column=len(dates)+3, value=plus).font   = GREEN_BOLD
        ws.cell(row=row, column=len(dates)+4, value=minus).font  = RED_BOLD
        ws.cell(row=row, column=len(dates)+5, value=excuse).font = BLUE_FONT
        apply_data_row(ws, row, total_cols, zebra=(idx % 2 == 0))

    ws.column_dimensions['A'].width = 4
    ws.column_dimensions['B'].width = 26
    for ci in range(3, total_cols + 1):
        ws.column_dimensions[get_column_letter(ci)].width = 4

    fp = os.path.join(REPORTS_DIR, f"oylik_{group_id}_{year}_{month:02d}.xlsx")
    wb.save(fp)
    return fp


# ===================== YILLIK =====================
def generate_yearly_excel(year: int, group_id: int) -> str:
    ensure_reports_dir()
    group    = get_group_by_id(group_id)
    students = get_group_students(group_id)

    start_str = f"{year}-01-01"
    end_str   = f"{year}-12-31"
    records   = get_attendance_range(start_str, end_str, group_id)

    att_map = {}
    for r in records:
        att_map.setdefault(r["student_id"], {})[r["date"]] = {
            "status": r["status"], "reason": r["reason"] or ""
        }

    wb = Workbook()

    # Umumiy varaq
    ws_sum = wb.active
    ws_sum.title = "Yillik umumiy"
    sum_cols = 16  # #, FIO, 12 oy, jami+, jami-

    set_title(ws_sum, f"{group['name']} — {year} yil | Yillik davomat xulosasi", sum_cols, 1)
    ws_sum.merge_cells(start_row=2, start_column=1, end_row=2, end_column=sum_cols)
    ws_sum["A2"] = f"Kurator: {group['kurator_name']}  |  Sardor: {group['sardar_name'] or '—'}"
    ws_sum["A2"].font = Font(italic=True, size=10, color="595959")
    ws_sum["A2"].alignment = CENTER

    ws_sum.cell(row=3, column=1, value="#")
    ws_sum.cell(row=3, column=2, value="F.I.O")
    for mi in range(1, 13):
        ws_sum.cell(row=3, column=mi+2, value=OY_NOMLARI[mi-1][:3])
    ws_sum.cell(row=3, column=15, value="✅ Jami")
    ws_sum.cell(row=3, column=16, value="❌ Jami")
    apply_header(ws_sum, 3, sum_cols)
    ws_sum.row_dimensions[3].height = 25

    for idx, st in enumerate(students, 1):
        row  = idx + 3
        total_plus  = 0
        total_minus = 0
        ws_sum.cell(row=row, column=1, value=idx)
        ws_sum.cell(row=row, column=2, value=st["full_name"])

        for mi in range(1, 13):
            m_start = date(year, mi, 1)
            m_end   = date(year, mi+1, 1) - timedelta(days=1) if mi < 12 else date(year, 12, 31)
            plus = minus = 0
            cur = m_start
            while cur <= m_end:
                if cur.weekday() in OQUV_KUNLARI:
                    dk  = cur.strftime("%Y-%m-%d")
                    att = att_map.get(st["id"], {}).get(dk)
                    if att:
                        if att["status"] == "+":
                            plus += 1
                        elif att["status"] in ["-", "s"]:
                            minus += 1
                cur += timedelta(days=1)
            total_plus  += plus
            total_minus += minus
            c = ws_sum.cell(row=row, column=mi+2, value=f"{plus}/{plus+minus}" if plus+minus > 0 else "")
            c.alignment = CENTER
            if plus + minus > 0:
                ratio = plus / (plus + minus)
                if ratio >= 0.9:
                    c.fill = GREEN_FILL; c.font = GREEN_BOLD
                elif ratio < 0.7:
                    c.fill = RED_FILL;   c.font = RED_BOLD

        ws_sum.cell(row=row, column=15, value=total_plus).font  = GREEN_BOLD
        ws_sum.cell(row=row, column=16, value=total_minus).font = RED_BOLD
        apply_data_row(ws_sum, row, sum_cols, zebra=(idx % 2 == 0))

    ws_sum.column_dimensions['A'].width = 4
    ws_sum.column_dimensions['B'].width = 26
    for ci in range(3, sum_cols + 1):
        ws_sum.column_dimensions[get_column_letter(ci)].width = 7

    # Har oy uchun alohida varaq
    for mi in range(1, 13):
        m_start = date(year, mi, 1)
        m_end   = date(year, mi+1, 1) - timedelta(days=1) if mi < 12 else date(year, 12, 31)
        dates_m = []
        cur = m_start
        while cur <= m_end:
            if cur.weekday() in OQUV_KUNLARI:
                dates_m.append(cur)
            cur += timedelta(days=1)
        if not dates_m:
            continue

        ws_m       = wb.create_sheet(title=OY_NOMLARI[mi-1])
        m_cols     = 2 + len(dates_m) + 2
        set_title(ws_m, f"{OY_NOMLARI[mi-1]} {year}", m_cols, 1)
        ws_m.cell(row=2, column=1, value="#")
        ws_m.cell(row=2, column=2, value="F.I.O")
        for ci, d in enumerate(dates_m, 3):
            ws_m.cell(row=2, column=ci, value=d.day)
        ws_m.cell(row=2, column=m_cols-1, value="✅")
        ws_m.cell(row=2, column=m_cols,   value="❌")
        apply_header(ws_m, 2, m_cols)

        for idx, st in enumerate(students, 1):
            row  = idx + 2
            plus = minus = 0
            ws_m.cell(row=row, column=1, value=idx)
            ws_m.cell(row=row, column=2, value=st["full_name"])
            for ci, d in enumerate(dates_m, 3):
                dk  = d.strftime("%Y-%m-%d")
                att = att_map.get(st["id"], {}).get(dk)
                if att:
                    s = att["status"]
                    if s == "+":
                        ws_m.cell(row=row, column=ci, value="+").font = GREEN_BOLD
                        ws_m.cell(row=row, column=ci).fill = GREEN_FILL
                        plus += 1
                    elif s == "-":
                        ws_m.cell(row=row, column=ci, value="-").font = RED_BOLD
                        ws_m.cell(row=row, column=ci).fill = RED_FILL
                        minus += 1
                    elif s == "s":
                        ws_m.cell(row=row, column=ci, value="S").font = BLUE_FONT
                        ws_m.cell(row=row, column=ci).fill = YELLOW_FILL
                        minus += 1
            ws_m.cell(row=row, column=m_cols-1, value=plus).font  = GREEN_BOLD
            ws_m.cell(row=row, column=m_cols,   value=minus).font = RED_BOLD
            apply_data_row(ws_m, row, m_cols, zebra=(idx % 2 == 0))

        ws_m.column_dimensions['A'].width = 4
        ws_m.column_dimensions['B'].width = 26
        for ci in range(3, m_cols + 1):
            ws_m.column_dimensions[get_column_letter(ci)].width = 4

    fp = os.path.join(REPORTS_DIR, f"yillik_{group_id}_{year}.xlsx")
    wb.save(fp)
    return fp
