"""Keyboard va inline keyboardlar"""
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from config import OY_NOMLARI


# ============================
# REPLY KEYBOARDS
# ============================

def super_admin_menu():
    """Bosh Admin asosiy menyu"""
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👥 Kuratorlar"), KeyboardButton(text="🏫 Guruhlar")],
            [KeyboardButton(text="📊 Hisobotlar"), KeyboardButton(text="👨‍🎓 O'quvchilar")],
            [KeyboardButton(text="📋 Foydalanuvchilar"), KeyboardButton(text="📈 Statistika")],
            [KeyboardButton(text="⚙️ Bot haqida")]
        ],
        resize_keyboard=True
    )
    return kb


def kurator_menu():
    """Kurator asosiy menyu"""
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Davomat qilish")],
            [KeyboardButton(text="🏫 Mening guruhlarim"), KeyboardButton(text="➕ Guruh yaratish")],
            [KeyboardButton(text="📊 Hisobotlar"), KeyboardButton(text="👨‍🎓 O'quvchilar")],
            [KeyboardButton(text="⚙️ Sozlamalar")]
        ],
        resize_keyboard=True
    )
    return kb


def sardar_menu():
    """Guruh sardori asosiy menyu"""
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📋 Davomat qilish")],
            [KeyboardButton(text="📊 Hisobotlar"), KeyboardButton(text="👨‍🎓 O'quvchilar")],
            [KeyboardButton(text="⚙️ Sozlamalar")]
        ],
        resize_keyboard=True
    )
    return kb


# ============================
# INLINE KEYBOARDS
# ============================

def attendance_student_keyboard(students, current_statuses=None):
    """O'quvchilar ro'yxati - davomat uchun"""
    if current_statuses is None:
        current_statuses = {}

    buttons = []
    for student in students:
        sid = student["id"]
        name = student["full_name"]
        status = current_statuses.get(sid, None)

        if status == "+":
            emoji = "✅"
        elif status == "-":
            emoji = "❌"
        else:
            emoji = "⬜"

        buttons.append([
            InlineKeyboardButton(
                text=f"{emoji} {name}",
                callback_data=f"att_stu_{sid}"
            )
        ])

    # Belgilangan o'quvchilar sonini hisoblash
    done = len([s for s in current_statuses.values() if s in ["+", "-"]])
    total = len(students)

    buttons.append([
        InlineKeyboardButton(
            text=f"💾 Saqlash ({done}/{total})",
            callback_data="att_save"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def attendance_status_keyboard(student_id: int):
    """Keldi/Kelmadi/Sababli tanlash"""
    buttons = [
        [
            InlineKeyboardButton(text="✅ Keldi", callback_data=f"status_{student_id}_plus"),
            InlineKeyboardButton(text="❌ Kelmadi", callback_data=f"status_{student_id}_minus"),
            InlineKeyboardButton(text="📝 Sababli", callback_data=f"status_{student_id}_excuse"),
        ],
        [
            InlineKeyboardButton(text="🔙 Orqaga", callback_data="att_back")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def report_type_keyboard(group_id: int = None):
    """Hisobot turi tanlash"""
    suffix = f"_{group_id}" if group_id else ""
    buttons = [
        [InlineKeyboardButton(text="📅 Bugungi davomat", callback_data=f"report_daily{suffix}")],
        [InlineKeyboardButton(text="📊 Haftalik hisobot", callback_data=f"report_weekly{suffix}")],
        [InlineKeyboardButton(text="📈 Oylik hisobot", callback_data=f"report_monthly{suffix}")],
        [InlineKeyboardButton(text="📆 Yillik hisobot", callback_data=f"report_yearly{suffix}")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def month_selection_keyboard(year: int, group_id: int = None):
    """Oy tanlash"""
    buttons = []
    row = []
    for i, month in enumerate(OY_NOMLARI, 1):
        cb = f"month_{year}_{i}"
        if group_id:
            cb += f"_{group_id}"
        row.append(InlineKeyboardButton(text=month[:3], callback_data=cb))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    # Yil o'zgartirish
    yprev = f"year_{year - 1}"
    ynext = f"year_{year + 1}"
    if group_id:
        yprev += f"_{group_id}"
        ynext += f"_{group_id}"

    buttons.append([
        InlineKeyboardButton(text=f"◀️ {year - 1}", callback_data=yprev),
        InlineKeyboardButton(text=str(year), callback_data="noop"),
        InlineKeyboardButton(text=f"{year + 1} ▶️", callback_data=ynext),
    ])
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def year_selection_keyboard(group_id: int = None):
    """Yil tanlash (yillik hisobot uchun)"""
    from datetime import date
    current_year = date.today().year
    buttons = []
    row = []
    for y in range(current_year - 2, current_year + 1):
        cb = f"yearly_{y}"
        if group_id:
            cb += f"_{group_id}"
        row.append(InlineKeyboardButton(text=str(y), callback_data=cb))
    buttons.append(row)
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def groups_list_keyboard(groups, action_prefix: str = "group"):
    """Guruhlar ro'yxati inline"""
    buttons = []
    for g in groups:
        buttons.append([
            InlineKeyboardButton(
                text=f"🏫 {g['name']}",
                callback_data=f"{action_prefix}_{g['id']}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def group_manage_keyboard(group_id: int, has_sardar: bool = False):
    """Guruhni boshqarish"""
    buttons = [
        [InlineKeyboardButton(text="👨‍🎓 O'quvchilar", callback_data=f"gstudents_{group_id}")],
        [InlineKeyboardButton(text="➕ O'quvchi qo'shish", callback_data=f"gaddstudent_{group_id}")],
    ]
    if not has_sardar:
        buttons.append([
            InlineKeyboardButton(text="👤 Guruh sardori qo'shish", callback_data=f"addsardar_{group_id}")
        ])
    else:
        buttons.append([
            InlineKeyboardButton(text="🔄 Sardorni almashtirish", callback_data=f"addsardar_{group_id}")
        ])

    buttons.extend([
        [InlineKeyboardButton(text="📊 Guruh hisoboti", callback_data=f"greport_{group_id}")],
        [InlineKeyboardButton(text="✏️ Nomini o'zgartirish", callback_data=f"grename_{group_id}")],
        [InlineKeyboardButton(text="🗑 Guruhni o'chirish", callback_data=f"gdelete_{group_id}")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_groups")],
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def students_list_keyboard(students, group_id: int, show_remove: bool = True):
    """O'quvchilar ro'yxati inline"""
    buttons = []
    for st in students:
        row = [InlineKeyboardButton(
            text=f"👤 {st['full_name']}",
            callback_data=f"student_info_{st['id']}"
        )]
        if show_remove:
            row.append(InlineKeyboardButton(
                text="❌",
                callback_data=f"remove_student_{st['id']}_{group_id}"
            ))
        buttons.append(row)

    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data=f"group_{group_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admins_manage_keyboard(admin_id: int, role: str):
    """Adminni boshqarish"""
    buttons = [
        [InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"remove_admin_{admin_id}")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="back_admins")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_keyboard(action: str, data: str = ""):
    """Tasdiqlash"""
    buttons = [
        [
            InlineKeyboardButton(text="✅ Ha, tasdiqlash", callback_data=f"confirm_yes_{action}_{data}"),
            InlineKeyboardButton(text="❌ Bekor", callback_data="confirm_no"),
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cancel_keyboard():
    """Bekor qilish tugmasi"""
    buttons = [[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_action")]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
