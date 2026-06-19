"""Bot handlerlari - To'liq professional versiya (barcha xatolar tuzatilgan)"""
import logging
from datetime import date, datetime, timedelta
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from config import (
    OQUV_KUNLARI, KUN_NOMLARI, OY_NOMLARI,
    ROLE_SUPER_ADMIN, ROLE_KURATOR, ROLE_SARDAR, SUPER_ADMIN_ID
)
from database import (
    log_user, get_all_users, get_bot_stats,
    get_admin_by_id, is_super_admin, is_kurator, is_sardar,
    get_all_admins, get_kuratorlar,
    add_kurator, add_sardar, remove_admin_by_id,
    create_group, get_all_groups, get_group_by_id,
    get_kurator_groups, get_sardar_group, delete_group, rename_group,
    add_student, remove_student, get_group_students,
    get_student_by_id, get_students_count_by_group,
    mark_attendance, get_attendance_by_date, get_attendance_range,
    is_attendance_done
)
from keyboards import (
    super_admin_menu, kurator_menu, sardar_menu,
    attendance_student_keyboard, attendance_status_keyboard,
    report_type_keyboard, month_selection_keyboard, year_selection_keyboard,
    groups_list_keyboard, group_manage_keyboard, students_list_keyboard,
    confirm_keyboard, cancel_keyboard
)
from excel_reports import (
    generate_daily_excel, generate_weekly_excel,
    generate_monthly_excel, generate_yearly_excel
)

logger = logging.getLogger(__name__)
router = Router()


# =====================================================
# FSM States
# =====================================================
class AddKuratorStates(StatesGroup):
    waiting_id   = State()
    waiting_name = State()


class AddSardarStates(StatesGroup):
    waiting_id   = State()
    waiting_name = State()


class CreateGroupStates(StatesGroup):
    waiting_name = State()


class AddStudentStates(StatesGroup):
    waiting_name = State()


class AttendanceStates(StatesGroup):
    marking        = State()
    waiting_reason = State()


class RenameGroupStates(StatesGroup):
    waiting_name = State()


# =====================================================
# Yordamchi funksiyalar
# =====================================================
def get_main_menu(user_id: int):
    if is_super_admin(user_id):
        return super_admin_menu()
    elif is_kurator(user_id):
        return kurator_menu()
    elif is_sardar(user_id):
        return sardar_menu()
    return None


def can_do_attendance(user_id: int) -> bool:
    return is_sardar(user_id) or is_kurator(user_id)


def can_manage_group(user_id: int) -> bool:
    return is_kurator(user_id) or is_super_admin(user_id)


def can_see_reports(user_id: int) -> bool:
    return is_super_admin(user_id) or is_kurator(user_id) or is_sardar(user_id)


# =====================================================
# /start
# =====================================================
@router.message(Command("start"))
async def cmd_start(message: Message):
    user_id  = message.from_user.id
    username = message.from_user.username or ""
    fullname = message.from_user.full_name or "Nomsiz"
    log_user(user_id, username, fullname)

    if is_super_admin(user_id):
        stats = get_bot_stats()
        await message.answer(
            f"👑 BOSH ADMIN PANELI\n\n"
            f"Assalomu alaykum, {fullname}!\n\n"
            f"📊 Tezkor statistika:\n"
            f"  👥 Foydalanuvchilar: {stats['users']}\n"
            f"  🏫 Guruhlar: {stats['groups']}\n"
            f"  👨‍🎓 O'quvchilar: {stats['students']}\n"
            f"  👤 Adminlar: {stats['admins']}\n\n"
            f"Pastdagi menyudan foydalaning 👇",
            reply_markup=super_admin_menu()
        )
    elif is_kurator(user_id):
        groups = get_kurator_groups(user_id)
        await message.answer(
            f"👨‍🏫 KURATOR PANELI\n\n"
            f"Assalomu alaykum, {fullname}!\n\n"
            f"🏫 Guruhlaringiz: {len(groups)} ta\n\n"
            f"Pastdagi menyudan foydalaning 👇",
            reply_markup=kurator_menu()
        )
    elif is_sardar(user_id):
        group = get_sardar_group(user_id)
        if group:
            count = get_students_count_by_group(group['id'])
            today_str = date.today().strftime("%Y-%m-%d")
            done = is_attendance_done(today_str, group['id'])
            await message.answer(
                f"👨‍🎓 GURUH SARDORI PANELI\n\n"
                f"Assalomu alaykum, {fullname}!\n\n"
                f"🏫 Guruh: {group['name']}\n"
                f"👥 O'quvchilar: {count} ta\n"
                f"📋 Bugungi davomat: {'✅ Qilingan' if done else '❌ Hali qilinmagan'}\n\n"
                f"Pastdagi menyudan foydalaning 👇",
                reply_markup=sardar_menu()
            )
        else:
            await message.answer(
                f"⚠️ Siz hali hech qaysi guruhga biriktirilmadingiz.\n"
                f"Kuratoringiz sizni guruhga qo'shishi kerak.",
                reply_markup=sardar_menu()
            )
    else:
        await message.answer(
            f"❌ Siz bu botdan foydalana olmaysiz.\n\n"
            f"🆔 Sizning Telegram ID: <code>{user_id}</code>\n"
            f"{'📱 @' + username if username else ''}\n\n"
            f"💡 Kurator yoki Bosh Admin sizni tizimga qo'shishi kerak.\n"
            f"Shu IDni adminga yuboring.",
            parse_mode="HTML"
        )


# =====================================================
# /help va /cancel
# =====================================================
@router.message(Command("help"))
async def cmd_help(message: Message):
    user_id = message.from_user.id
    log_user(user_id, message.from_user.username or "", message.from_user.full_name or "")
    if is_super_admin(user_id):
        text = (
            "📖 BOSH ADMIN BUYRUQLARI\n\n"
            "/start — Asosiy menyu\n"
            "/stats — Statistika\n"
            "/users — Foydalanuvchilar\n"
            "/admins — Adminlar ro'yxati\n"
            "/addkurator — Kurator qo'shish\n"
            "/removekurator [ID] — Kurator o'chirish\n"
            "/groups — Barcha guruhlar\n"
            "/allstudents — Barcha o'quvchilar\n"
            "/report — Hisobot\n"
        )
    elif is_kurator(user_id):
        text = (
            "📖 KURATOR BUYRUQLARI\n\n"
            "/start — Asosiy menyu\n"
            "/newgroup — Yangi guruh\n"
            "/mygroups — Mening guruhlarim\n"
            "/addstudent — O'quvchi qo'shish\n"
            "/addsardar — Sardor qo'shish\n"
            "/davomat — Davomat qilish\n"
            "/report — Hisobot\n"
        )
    elif is_sardar(user_id):
        text = (
            "📖 GURUH SARDORI BUYRUQLARI\n\n"
            "/start — Asosiy menyu\n"
            "/davomat — Davomat qilish\n"
            "/mystudents — O'quvchilar\n"
            "/report — Hisobot\n"
        )
    else:
        text = "❌ Siz bu botdan foydalana olmaysiz."
    await message.answer(text)


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    menu = get_main_menu(message.from_user.id)
    if menu:
        await message.answer("❌ Bekor qilindi.", reply_markup=menu)
    else:
        await message.answer("❌ Bekor qilindi.")


# =====================================================
# BOSH ADMIN — Foydalanuvchilar, Statistika, Bot haqida
# =====================================================
@router.message(F.text == "📋 Foydalanuvchilar")
@router.message(Command("users"))
async def menu_users(message: Message):
    if not is_super_admin(message.from_user.id):
        return
    users = get_all_users()
    if not users:
        await message.answer("👥 Hali hech kim botga kirmagan.")
        return
    text = f"👥 BOTGA KIRGAN FOYDALANUVCHILAR ({len(users)} ta)\n\n"
    for i, u in enumerate(users, 1):
        uname = f"@{u['username']}" if u['username'] else "—"
        first = str(u['first_seen'])[:10] if u['first_seen'] else "—"
        text += f"{i}. {u['full_name']} | {uname} | ID: <code>{u['telegram_id']}</code> | {first}\n"
    for part in [text[i:i+4000] for i in range(0, len(text), 4000)]:
        await message.answer(part, parse_mode="HTML")


@router.message(F.text == "📈 Statistika")
@router.message(Command("stats"))
async def menu_stats(message: Message):
    if not is_super_admin(message.from_user.id):
        return
    s = get_bot_stats()
    await message.answer(
        f"📈 BOT STATISTIKASI\n\n"
        f"👥 Jami foydalanuvchilar: {s['users']}\n"
        f"👤 Adminlar (kurator+sardor): {s['admins']}\n"
        f"🏫 Faol guruhlar: {s['groups']}\n"
        f"👨‍🎓 Faol o'quvchilar: {s['students']}\n"
        f"📅 Davomat qilingan kunlar: {s['attendance_days']}\n"
    )


@router.message(F.text == "⚙️ Bot haqida")
async def menu_bot_info(message: Message):
    if not is_super_admin(message.from_user.id):
        return
    admins = get_all_admins()
    kuratorlar = [a for a in admins if a['role'] == ROLE_KURATOR]
    sardorlar  = [a for a in admins if a['role'] == ROLE_SARDAR]
    s = get_bot_stats()
    text = (
        f"⚙️ BOT MA'LUMOTLARI\n\n"
        f"🤖 Davomat Bot — Professional versiya\n"
        f"👑 Bosh Admin ID: <code>{SUPER_ADMIN_ID}</code>\n\n"
        f"📊 Statistika:\n"
        f"  👥 Foydalanuvchilar: {s['users']}\n"
        f"  🏫 Guruhlar: {s['groups']}\n"
        f"  👨‍🎓 O'quvchilar: {s['students']}\n\n"
        f"👨‍🏫 Kuratorlar ({len(kuratorlar)}):\n"
    )
    for k in kuratorlar:
        uname = f"@{k['username']}" if k['username'] else "—"
        text += f"  • {k['full_name']} ({uname})\n"
    text += f"\n👨‍🎓 Guruh sardorlari ({len(sardorlar)}):\n"
    for s2 in sardorlar:
        uname = f"@{s2['username']}" if s2['username'] else "—"
        text += f"  • {s2['full_name']} ({uname})\n"
    await message.answer(text, parse_mode="HTML")


# =====================================================
# BOSH ADMIN — Kuratorlar boshqaruvi
# =====================================================
@router.message(F.text == "👥 Kuratorlar")
@router.message(Command("admins"))
async def menu_kuratorlar(message: Message):
    if not is_super_admin(message.from_user.id):
        return
    kuratorlar = get_kuratorlar()
    if not kuratorlar:
        text = "👨‍🏫 Hali kurator qo'shilmagan.\n\n"
    else:
        text = f"👨‍🏫 KURATORLAR RO'YXATI ({len(kuratorlar)} ta)\n\n"
        for i, k in enumerate(kuratorlar, 1):
            uname  = f"@{k['username']}" if k['username'] else "—"
            groups = get_kurator_groups(k['telegram_id'])
            text += (
                f"{i}. {k['full_name']}\n"
                f"   🆔 ID: <code>{k['telegram_id']}</code>\n"
                f"   📱 Username: {uname}\n"
                f"   🏫 Guruhlar: {len(groups)} ta\n\n"
            )
    text += "➕ Kurator qo'shish: /addkurator\n"
    text += "➖ O'chirish: /removekurator [ID]"
    await message.answer(text, parse_mode="HTML")


# =====================================================
# BOSH ADMIN — Kurator qo'shish / o'chirish
# =====================================================
@router.message(Command("addkurator"))
async def cmd_add_kurator(message: Message, state: FSMContext):
    if not is_super_admin(message.from_user.id):
        await message.answer("❌ Bu buyruq faqat Bosh Admin uchun.")
        return
    await state.set_state(AddKuratorStates.waiting_id)
    await message.answer(
        "👨‍🏫 KURATOR QO'SHISH\n\n"
        "Kuratorning Telegram ID raqamini yuboring.\n\n"
        "💡 ID olish: u odam @userinfobot ga /start bossin\n"
        "Yoki shu botga /start bossin — ID ko'rinadi.\n\n"
        "❌ Bekor: /cancel",
        reply_markup=cancel_keyboard()
    )


@router.message(AddKuratorStates.waiting_id)
async def add_kurator_id(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=super_admin_menu())
        return
    try:
        admin_id = int(message.text.strip())
    except (ValueError, AttributeError):
        await message.answer("❌ Faqat raqam kiriting!\nQaytadan:")
        return
    if admin_id == SUPER_ADMIN_ID:
        await state.clear()
        await message.answer("❌ Bu Bosh Admin IDsi!", reply_markup=super_admin_menu())
        return
    existing = get_admin_by_id(admin_id)
    if existing:
        await state.clear()
        await message.answer(
            f"⚠️ Bu foydalanuvchi allaqachon tizimda!\n"
            f"👤 {existing['full_name']} — {existing['role']}",
            reply_markup=super_admin_menu()
        )
        return
    await state.update_data(new_id=admin_id)
    await state.set_state(AddKuratorStates.waiting_name)
    await message.answer(
        f"✅ ID: <code>{admin_id}</code>\n\n"
        f"Kuratorning to'liq ismini kiriting (F.I.O):",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )


@router.message(AddKuratorStates.waiting_name)
async def add_kurator_name(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=super_admin_menu())
        return
    fullname = message.text.strip()
    if len(fullname) < 3:
        await message.answer("❌ Ism juda qisqa! Kamida 3 harf kiriting:")
        return
    data = await state.get_data()
    new_id = data['new_id']
    success = add_kurator(new_id, fullname, "", added_by=message.from_user.id)
    await state.clear()
    if success:
        await message.answer(
            f"✅ KURATOR QO'SHILDI!\n\n"
            f"👤 Ism: {fullname}\n"
            f"🆔 ID: <code>{new_id}</code>\n\n"
            f"Endi u /start bosib botga kira oladi.",
            parse_mode="HTML",
            reply_markup=super_admin_menu()
        )
    else:
        await message.answer("❌ Xatolik yuz berdi.", reply_markup=super_admin_menu())


@router.message(Command("removekurator"))
async def cmd_remove_kurator(message: Message):
    if not is_super_admin(message.from_user.id):
        return
    args = message.text.replace("/removekurator", "").strip()
    if not args:
        kuratorlar = get_kuratorlar()
        if not kuratorlar:
            await message.answer("ℹ️ Kuratorlar yo'q.")
            return
        text = "👨‍🏫 O'chirish uchun ID yozing:\n\n"
        for k in kuratorlar:
            text += f"🆔 <code>{k['telegram_id']}</code> — {k['full_name']}\n"
        text += "\nMisol: /removekurator 123456789"
        await message.answer(text, parse_mode="HTML")
        return
    try:
        kid = int(args)
    except ValueError:
        await message.answer("❌ ID raqam bo'lishi kerak!")
        return
    admin = get_admin_by_id(kid)
    if not admin:
        await message.answer("❌ Bu IDda kurator topilmadi.")
        return
    if admin['role'] != ROLE_KURATOR:
        await message.answer(f"❌ Bu odam kurator emas, u — {admin['role']}.")
        return
    success = remove_admin_by_id(kid)
    if success:
        await message.answer(f"✅ Kurator o'chirildi: {admin['full_name']}")
    else:
        await message.answer("❌ O'chirishda xatolik.")


# =====================================================
# GURUHLAR — Ko'rish va boshqarish
# =====================================================
@router.message(F.text == "🏫 Guruhlar")
@router.message(Command("groups"))
async def menu_all_groups(message: Message):
    if not is_super_admin(message.from_user.id):
        return
    groups = get_all_groups()
    if not groups:
        await message.answer("🏫 Hali guruh yaratilmagan.")
        return
    text = f"🏫 BARCHA GURUHLAR ({len(groups)} ta)\n\n"
    for i, g in enumerate(groups, 1):
        sname = g['sardar_name'] or "Yo'q"
        count = get_students_count_by_group(g['id'])
        text += (
            f"{i}. 🏫 {g['name']}\n"
            f"   👨‍🏫 Kurator: {g['kurator_name']}\n"
            f"   👨‍🎓 Sardor: {sname}\n"
            f"   👥 O'quvchilar: {count} ta\n\n"
        )
    await message.answer(text)


@router.message(F.text == "🏫 Mening guruhlarim")
@router.message(Command("mygroups"))
async def menu_my_groups(message: Message):
    if not is_kurator(message.from_user.id):
        return
    groups = get_kurator_groups(message.from_user.id)
    if not groups:
        await message.answer(
            "🏫 Siz hali guruh yaratmadingiz.\n\n"
            "➕ Yangi guruh yaratish tugmasini bosing."
        )
        return
    await message.answer(
        f"🏫 MENING GURUHLARIM ({len(groups)} ta)\nGuruhni tanlang:",
        reply_markup=groups_list_keyboard(groups, "grp")
    )


@router.message(F.text == "➕ Guruh yaratish")
@router.message(Command("newgroup"))
async def menu_create_group(message: Message, state: FSMContext):
    if not is_kurator(message.from_user.id):
        return
    await state.set_state(CreateGroupStates.waiting_name)
    await message.answer(
        "🏫 YANGI GURUH YARATISH\n\n"
        "Guruh nomini kiriting:\nMisol: 11-A sinf, IT-22, Matematika\n\n"
        "❌ Bekor: /cancel",
        reply_markup=cancel_keyboard()
    )


@router.message(CreateGroupStates.waiting_name)
async def process_group_name(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=kurator_menu())
        return
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("❌ Guruh nomi juda qisqa!")
        return
    group_id = create_group(name, message.from_user.id)
    await state.clear()
    await message.answer(
        f"✅ GURUH YARATILDI!\n\n"
        f"🏫 Nomi: {name}\n"
        f"🆔 Guruh ID: {group_id}\n\n"
        f"Keyingi qadamlar:\n"
        f"👤 Sardor qo'shish: /addsardar\n"
        f"👨‍🎓 O'quvchi qo'shish: /addstudent",
        reply_markup=kurator_menu()
    )


# --- Guruh callback (prefix: grp_ — att_ bilan to'qnashuv yo'q) ---
@router.callback_query(F.data.startswith("grp_"))
async def group_manage_cb(callback: CallbackQuery):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("grp_", ""))
    group = get_group_by_id(group_id)
    if not group:
        await callback.answer("❌ Guruh topilmadi")
        return
    count = get_students_count_by_group(group_id)
    sname = group['sardar_name'] or "Qo'shilmagan"
    await callback.message.edit_text(
        f"🏫 GURUH: {group['name']}\n\n"
        f"👨‍🏫 Kurator: {group['kurator_name']}\n"
        f"👨‍🎓 Sardor: {sname}\n"
        f"👥 O'quvchilar: {count} ta\n"
        f"📅 Yaratilgan: {str(group['created_at'])[:10]}\n\n"
        f"Amalni tanlang:",
        reply_markup=group_manage_keyboard(group_id, has_sardar=bool(group['sardar_id']))
    )


@router.callback_query(F.data == "back_groups")
async def back_to_groups(callback: CallbackQuery):
    user_id = callback.from_user.id
    if is_kurator(user_id):
        groups = get_kurator_groups(user_id)
    else:
        groups = get_all_groups()
    if not groups:
        await callback.message.edit_text("🏫 Guruhlar yo'q.")
        return
    await callback.message.edit_text(
        "🏫 Guruhni tanlang:",
        reply_markup=groups_list_keyboard(groups, "grp")
    )


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer()


# =====================================================
# O'QUVCHILAR — Ko'rish, qo'shish, o'chirish
# =====================================================
@router.callback_query(F.data.startswith("gstudents_"))
async def group_students_cb(callback: CallbackQuery):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("gstudents_", ""))
    group    = get_group_by_id(group_id)
    students = get_group_students(group_id)
    if not students:
        await callback.message.edit_text(
            f"🏫 {group['name']}\n\n👨‍🎓 O'quvchilar yo'q.",
            reply_markup=group_manage_keyboard(group_id, has_sardar=bool(group['sardar_id']))
        )
        return
    await callback.message.edit_text(
        f"🏫 {group['name']}\n👨‍🎓 O'quvchilar ({len(students)} ta):\n\n"
        f"❌ tugmasi bilan o'chirishingiz mumkin:",
        reply_markup=students_list_keyboard(students, group_id)
    )


@router.callback_query(F.data.startswith("remove_student_"))
async def remove_student_cb(callback: CallbackQuery):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    parts      = callback.data.split("_")
    student_id = int(parts[2])
    group_id   = int(parts[3])
    student    = get_student_by_id(student_id)
    if student:
        remove_student(student_id)
        await callback.answer(f"✅ {student['full_name']} o'chirildi")
        students = get_group_students(group_id)
        group    = get_group_by_id(group_id)
        if students:
            await callback.message.edit_text(
                f"🏫 {group['name']}\n👨‍🎓 O'quvchilar ({len(students)} ta):",
                reply_markup=students_list_keyboard(students, group_id)
            )
        else:
            await callback.message.edit_text(
                f"🏫 {group['name']}\n\n👨‍🎓 O'quvchilar yo'q.",
                reply_markup=group_manage_keyboard(group_id, has_sardar=bool(group['sardar_id']))
            )
    else:
        await callback.answer("❌ O'quvchi topilmadi")


@router.callback_query(F.data.startswith("gaddstudent_"))
async def add_student_inline_cb(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("gaddstudent_", ""))
    group    = get_group_by_id(group_id)
    await state.set_state(AddStudentStates.waiting_name)
    await state.update_data(group_id=group_id)
    await callback.message.edit_text(
        f"➕ O'QUVCHI QO'SHISH\n🏫 Guruh: {group['name']}\n\n"
        f"To'liq ismini kiriting (F.I.O):\n\n❌ Bekor: /cancel"
    )


@router.message(Command("addstudent"))
async def cmd_add_student(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if not can_manage_group(user_id):
        return
    groups = get_kurator_groups(user_id) if is_kurator(user_id) else get_all_groups()
    if not groups:
        await message.answer("❌ Avval guruh yarating!")
        return
    if len(groups) == 1:
        await state.set_state(AddStudentStates.waiting_name)
        await state.update_data(group_id=groups[0]['id'])
        await message.answer(
            f"➕ O'QUVCHI QO'SHISH\n🏫 Guruh: {groups[0]['name']}\n\n"
            f"To'liq ismini kiriting:\n❌ Bekor: /cancel",
            reply_markup=cancel_keyboard()
        )
    else:
        await message.answer(
            "Qaysi guruhga o'quvchi qo'shmoqchisiz?",
            reply_markup=groups_list_keyboard(groups, "addstu_grp")
        )


@router.callback_query(F.data.startswith("addstu_grp_"))
async def addstudent_group_cb(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("addstu_grp_", ""))
    group    = get_group_by_id(group_id)
    await state.set_state(AddStudentStates.waiting_name)
    await state.update_data(group_id=group_id)
    await callback.message.edit_text(
        f"➕ O'QUVCHI QO'SHISH\n🏫 Guruh: {group['name']}\n\n"
        f"To'liq ismini kiriting:\n❌ Bekor: /cancel"
    )


@router.message(AddStudentStates.waiting_name)
async def process_student_name(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=get_main_menu(message.from_user.id))
        return
    name = message.text.strip()
    if len(name) < 3:
        await message.answer("❌ Ism juda qisqa! Kamida 3 harf kiriting:")
        return
    data     = await state.get_data()
    group_id = data['group_id']
    group    = get_group_by_id(group_id)
    add_student(name, group_id, message.from_user.id)
    count = get_students_count_by_group(group_id)
    await state.clear()
    await message.answer(
        f"✅ O'QUVCHI QO'SHILDI!\n\n"
        f"👤 {name}\n"
        f"🏫 Guruh: {group['name']}\n"
        f"👥 Jami: {count} ta",
        reply_markup=get_main_menu(message.from_user.id)
    )


@router.message(F.text == "👨‍🎓 O'quvchilar")
@router.message(Command("allstudents"))
@router.message(Command("mystudents"))
async def menu_students(message: Message):
    user_id = message.from_user.id
    log_user(user_id, message.from_user.username or "", message.from_user.full_name or "")
    if is_super_admin(user_id):
        groups = get_all_groups()
        if not groups:
            await message.answer("❌ Guruhlar yo'q.")
            return
        text  = "👨‍🎓 BARCHA O'QUVCHILAR\n\n"
        total = 0
        for g in groups:
            sts = get_group_students(g['id'])
            text += f"🏫 {g['name']} ({len(sts)} ta):\n"
            for i, s in enumerate(sts, 1):
                text += f"  {i}. {s['full_name']}\n"
            total += len(sts)
            text += "\n"
        text += f"📊 Jami: {total} ta"
        for part in [text[i:i+4000] for i in range(0, len(text), 4000)]:
            await message.answer(part)
    elif is_kurator(user_id):
        groups = get_kurator_groups(user_id)
        if not groups:
            await message.answer("❌ Sizda guruh yo'q.")
            return
        text  = "👨‍🎓 MENING GURUHLARIM O'QUVCHILARI\n\n"
        total = 0
        for g in groups:
            sts = get_group_students(g['id'])
            text += f"🏫 {g['name']} ({len(sts)} ta):\n"
            for i, s in enumerate(sts, 1):
                text += f"  {i}. {s['full_name']}\n"
            total += len(sts)
            text += "\n"
        text += f"📊 Jami: {total} ta\n\n➕ Qo'shish: /addstudent"
        for part in [text[i:i+4000] for i in range(0, len(text), 4000)]:
            await message.answer(part)
    elif is_sardar(user_id):
        group = get_sardar_group(user_id)
        if not group:
            await message.answer("❌ Siz hech qaysi guruhga biriktirilmadingiz.")
            return
        sts = get_group_students(group['id'])
        if not sts:
            await message.answer(f"🏫 {group['name']}\n\n❌ O'quvchilar yo'q.")
            return
        text = f"👨‍🎓 {group['name']} ({len(sts)} ta)\n\n"
        for i, s in enumerate(sts, 1):
            text += f"{i}. {s['full_name']}\n"
        await message.answer(text)
    else:
        await message.answer("❌ Ruxsat yo'q.")


# =====================================================
# GURUH SARDORI QO'SHISH
# =====================================================
@router.callback_query(F.data.startswith("addsardar_"))
async def addsardar_cb(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("addsardar_", ""))
    group    = get_group_by_id(group_id)
    await state.set_state(AddSardarStates.waiting_id)
    await state.update_data(group_id=group_id)
    await callback.message.edit_text(
        f"👨‍🎓 GURUH SARDORI QO'SHISH\n"
        f"🏫 Guruh: {group['name']}\n\n"
        f"Sardorning Telegram ID sini yuboring.\n\n"
        f"💡 ID olish: u odam @userinfobot ga /start bossin\n"
        f"Yoki shu botga /start bossin.\n\n"
        f"❌ Bekor: /cancel"
    )


@router.message(Command("addsardar"))
async def cmd_add_sardar(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if not can_manage_group(user_id):
        return
    groups = get_kurator_groups(user_id) if is_kurator(user_id) else get_all_groups()
    if not groups:
        await message.answer("❌ Avval guruh yarating!")
        return
    if len(groups) == 1:
        await state.set_state(AddSardarStates.waiting_id)
        await state.update_data(group_id=groups[0]['id'])
        await message.answer(
            f"👨‍🎓 GURUH SARDORI QO'SHISH\n🏫 {groups[0]['name']}\n\n"
            f"Sardorning Telegram ID sini kiriting:\n❌ Bekor: /cancel",
            reply_markup=cancel_keyboard()
        )
    else:
        await message.answer(
            "Qaysi guruhga sardor qo'shmoqchisiz?",
            reply_markup=groups_list_keyboard(groups, "addsardar")
        )


@router.message(AddSardarStates.waiting_id)
async def add_sardar_id(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=get_main_menu(message.from_user.id))
        return
    try:
        sardar_id = int(message.text.strip())
    except (ValueError, AttributeError):
        await message.answer("❌ Faqat raqam kiriting!")
        return
    if sardar_id == SUPER_ADMIN_ID:
        await state.clear()
        await message.answer("❌ Bu Bosh Admin IDsi!", reply_markup=get_main_menu(message.from_user.id))
        return
    existing = get_admin_by_id(sardar_id)
    if existing:
        await state.clear()
        await message.answer(
            f"⚠️ Bu foydalanuvchi allaqachon tizimda!\n"
            f"👤 {existing['full_name']} — {existing['role']}",
            reply_markup=get_main_menu(message.from_user.id)
        )
        return
    await state.update_data(sardar_tid=sardar_id)
    await state.set_state(AddSardarStates.waiting_name)
    await message.answer(
        f"✅ ID: <code>{sardar_id}</code>\n\nSardorning to'liq ismini kiriting:",
        parse_mode="HTML",
        reply_markup=cancel_keyboard()
    )


@router.message(AddSardarStates.waiting_name)
async def add_sardar_name(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=get_main_menu(message.from_user.id))
        return
    fullname = message.text.strip()
    if len(fullname) < 3:
        await message.answer("❌ Ism juda qisqa!")
        return
    data      = await state.get_data()
    sardar_id = data['sardar_tid']
    group_id  = data['group_id']
    group     = get_group_by_id(group_id)
    success   = add_sardar(sardar_id, fullname, "", group_id, added_by=message.from_user.id)
    await state.clear()
    if success:
        await message.answer(
            f"✅ GURUH SARDORI QO'SHILDI!\n\n"
            f"👤 {fullname}\n"
            f"🆔 ID: <code>{sardar_id}</code>\n"
            f"🏫 Guruh: {group['name']}\n\n"
            f"Endi u /start bosib botga kira oladi.",
            parse_mode="HTML",
            reply_markup=get_main_menu(message.from_user.id)
        )
    else:
        await message.answer("❌ Xatolik yuz berdi.", reply_markup=get_main_menu(message.from_user.id))


# =====================================================
# DAVOMAT (Sardar + Kurator)
# =====================================================
async def _open_attendance(event, state: FSMContext, group, today_str: str):
    """Davomat ekranini ochish (message yoki callback uchun)"""
    students = get_group_students(group['id'])
    if not students:
        text = f"❌ {group['name']} guruhida o'quvchilar yo'q.\nAvval o'quvchi qo'shing."
        if isinstance(event, Message):
            await event.answer(text)
        else:
            await event.message.edit_text(text)
        return

    existing = get_attendance_by_date(today_str, group['id'])
    statuses = {r["student_id"]: r["status"] for r in existing}
    reasons  = {}

    await state.set_state(AttendanceStates.marking)
    await state.update_data(date=today_str, group_id=group['id'], statuses=statuses, reasons=reasons)

    today    = datetime.strptime(today_str, "%Y-%m-%d").date()
    day_name = KUN_NOMLARI[today.weekday()]
    text = (
        f"📋 DAVOMAT — {today.strftime('%d.%m.%Y')} ({day_name})\n"
        f"🏫 Guruh: {group['name']}\n"
        f"👥 Jami: {len(students)} | ✅ Belgilangan: {len(statuses)}/{len(students)}\n\n"
        f"O'quvchini tanlang:"
    )
    kb = attendance_student_keyboard(students, statuses)
    if isinstance(event, Message):
        await event.answer(text, reply_markup=kb)
    else:
        await event.message.edit_text(text, reply_markup=kb)


@router.message(F.text == "📋 Davomat qilish")
@router.message(Command("davomat"))
async def menu_attendance(message: Message, state: FSMContext):
    user_id = message.from_user.id
    log_user(user_id, message.from_user.username or "", message.from_user.full_name or "")
    if not can_do_attendance(user_id):
        await message.answer("❌ Ruxsat yo'q.")
        return

    today = date.today()
    if today.weekday() not in OQUV_KUNLARI:
        await message.answer(
            f"📅 Bugun — {KUN_NOMLARI[today.weekday()]}.\nO'quv kuni emas."
        )
        return

    today_str = today.strftime("%Y-%m-%d")

    if is_sardar(user_id):
        group = get_sardar_group(user_id)
        if not group:
            await message.answer("❌ Siz hech qaysi guruhga biriktirilmadingiz.")
            return
        await _open_attendance(message, state, group, today_str)

    elif is_kurator(user_id):
        groups = get_kurator_groups(user_id)
        if not groups:
            await message.answer("❌ Sizda guruh yo'q. Avval guruh yarating.")
            return
        if len(groups) == 1:
            await _open_attendance(message, state, groups[0], today_str)
        else:
            await state.update_data(date=today_str)
            await message.answer(
                f"📋 DAVOMAT — {today.strftime('%d.%m.%Y')}\n\nQaysi guruh uchun?",
                reply_markup=groups_list_keyboard(groups, "davgrp")
            )


@router.callback_query(F.data.startswith("davgrp_"))
async def att_group_select(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_do_attendance(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id  = int(callback.data.replace("davgrp_", ""))
    group     = get_group_by_id(group_id)
    if not group:
        await callback.answer("❌ Guruh topilmadi")
        return
    data      = await state.get_data()
    today_str = data.get("date", date.today().strftime("%Y-%m-%d"))
    await _open_attendance(callback, state, group, today_str)


# --- Davomat inline callbacks ---
@router.callback_query(F.data == "att_save")
async def att_save_cb(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_do_attendance(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    data     = await state.get_data()
    statuses = data.get("statuses", {})
    reasons  = data.get("reasons", {})
    date_str = data.get("date")
    group_id = data.get("group_id")

    if not statuses:
        await callback.answer("⚠️ Hech kim belgilanmagan!", show_alert=True)
        return

    students = get_group_students(group_id)
    if len(statuses) < len(students):
        unmarked = [s['full_name'] for s in students if s['id'] not in statuses]
        names    = ", ".join(unmarked[:5])
        await callback.answer(
            f"⚠️ {len(unmarked)} ta o'quvchi belgilanmagan:\n{names}",
            show_alert=True
        )
        return

    for sid, status in statuses.items():
        reason = reasons.get(sid, "")
        mark_attendance(sid, group_id, date_str, status, reason, user_id)

    keldi   = sum(1 for s in statuses.values() if s == "+")
    kelmadi = sum(1 for s in statuses.values() if s == "-")
    sababli = sum(1 for s in statuses.values() if s == "s")
    await state.clear()
    await callback.message.edit_text(
        f"✅ DAVOMAT SAQLANDI!\n\n"
        f"📅 Sana: {date_str}\n"
        f"👥 Jami: {len(students)}\n"
        f"✅ Keldi: {keldi}\n"
        f"❌ Kelmadi: {kelmadi}\n"
        f"📝 Sababli: {sababli}"
    )


@router.callback_query(F.data == "att_back")
async def att_back_cb(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_do_attendance(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    data     = await state.get_data()
    statuses = data.get("statuses", {})
    date_str = data.get("date")
    group_id = data.get("group_id")
    students = get_group_students(group_id)
    group    = get_group_by_id(group_id)
    day_name = KUN_NOMLARI[datetime.strptime(date_str, "%Y-%m-%d").weekday()]
    await callback.message.edit_text(
        f"📋 DAVOMAT — {date_str} ({day_name})\n"
        f"🏫 Guruh: {group['name']}\n"
        f"👥 Jami: {len(students)} | ✅ Belgilangan: {len(statuses)}/{len(students)}\n\n"
        f"O'quvchini tanlang:",
        reply_markup=attendance_student_keyboard(students, statuses)
    )


@router.callback_query(F.data.startswith("att_stu_"))
async def att_student_select(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_do_attendance(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    student_id = int(callback.data.replace("att_stu_", ""))
    student    = get_student_by_id(student_id)
    if not student:
        await callback.answer("❌ O'quvchi topilmadi")
        return
    data     = await state.get_data()
    statuses = data.get("statuses", {})
    current  = statuses.get(student_id, "—")
    status_text = {"+" : "✅ Keldi", "-": "❌ Kelmadi", "s": "📝 Sababli"}.get(current, "⬜ Belgilanmagan")
    await callback.message.edit_text(
        f"👤 {student['full_name']}\n📊 Holat: {status_text}\n\nHolatni tanlang:",
        reply_markup=attendance_status_keyboard(student_id)
    )


# --- Status tanlash ---
@router.callback_query(F.data.startswith("status_"))
async def status_callback(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_do_attendance(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    parts      = callback.data.split("_")  # status_<id>_plus/minus/excuse
    student_id = int(parts[1])
    action     = parts[2]

    data     = await state.get_data()
    statuses = data.get("statuses", {})
    group_id = data.get("group_id")
    date_str = data.get("date")

    if action == "plus":
        statuses[student_id] = "+"
        await state.update_data(statuses=statuses)
        students = get_group_students(group_id)
        group    = get_group_by_id(group_id)
        day_name = KUN_NOMLARI[datetime.strptime(date_str, "%Y-%m-%d").weekday()]
        await callback.message.edit_text(
            f"📋 DAVOMAT — {date_str} ({day_name})\n"
            f"🏫 Guruh: {group['name']}\n"
            f"👥 Jami: {len(students)} | ✅ Belgilangan: {len(statuses)}/{len(students)}\n\n"
            f"O'quvchini tanlang:",
            reply_markup=attendance_student_keyboard(students, statuses)
        )
    elif action == "minus":
        statuses[student_id] = "-"
        await state.update_data(statuses=statuses)
        students = get_group_students(group_id)
        group    = get_group_by_id(group_id)
        day_name = KUN_NOMLARI[datetime.strptime(date_str, "%Y-%m-%d").weekday()]
        await callback.message.edit_text(
            f"📋 DAVOMAT — {date_str} ({day_name})\n"
            f"🏫 Guruh: {group['name']}\n"
            f"👥 Jami: {len(students)} | ✅ Belgilangan: {len(statuses)}/{len(students)}\n\n"
            f"O'quvchini tanlang:",
            reply_markup=attendance_student_keyboard(students, statuses)
        )
    elif action == "excuse":
        statuses[student_id] = "s"
        await state.update_data(statuses=statuses, current_student_id=student_id)
        await state.set_state(AttendanceStates.waiting_reason)
        student = get_student_by_id(student_id)
        await callback.message.edit_text(
            f"📝 SABABLI QO'YISH\n\n"
            f"👤 {student['full_name']}\n\n"
            f"Sababini yozing (kasallik, safar va h.k.):\n"
            f"Misol: Kasallik bilan"
        )


@router.message(AttendanceStates.waiting_reason)
async def process_reason(message: Message, state: FSMContext):
    user_id = message.from_user.id
    if not can_do_attendance(user_id):
        return
    reason = message.text.strip()

    data       = await state.get_data()
    student_id = data.get("current_student_id")
    statuses   = data.get("statuses", {})
    reasons    = data.get("reasons", {})
    group_id   = data.get("group_id")
    date_str   = data.get("date")

    reasons[student_id] = reason
    await state.update_data(reasons=reasons)
    await state.set_state(AttendanceStates.marking)

    students = get_group_students(group_id)
    group    = get_group_by_id(group_id)
    student  = get_student_by_id(student_id)
    day_name = KUN_NOMLARI[datetime.strptime(date_str, "%Y-%m-%d").weekday()]

    await message.answer(
        f"✅ Sababli belgilandi!\n"
        f"👤 {student['full_name']}: {reason}\n\n"
        f"📋 DAVOMAT — {date_str} ({day_name})\n"
        f"🏫 Guruh: {group['name']}\n"
        f"👥 Jami: {len(students)} | ✅ Belgilangan: {len(statuses)}/{len(students)}\n\n"
        f"O'quvchini tanlang:",
        reply_markup=attendance_student_keyboard(students, statuses)
    )


# =====================================================
# HISOBOTLAR
# =====================================================
@router.message(F.text == "📊 Hisobotlar")
@router.message(Command("report"))
async def menu_reports(message: Message):
    user_id = message.from_user.id
    log_user(user_id, message.from_user.username or "", message.from_user.full_name or "")
    if not can_see_reports(user_id):
        await message.answer("❌ Ruxsat yo'q.")
        return

    if is_super_admin(user_id):
        groups = get_all_groups()
    elif is_kurator(user_id):
        groups = get_kurator_groups(user_id)
    else:  # sardar
        group = get_sardar_group(user_id)
        groups = [group] if group else []

    if not groups:
        await message.answer("❌ Guruhlar yo'q.")
        return
    if len(groups) == 1:
        await message.answer(
            f"📊 HISOBOTLAR\n🏫 {groups[0]['name']}\n\nTurni tanlang:",
            reply_markup=report_type_keyboard(groups[0]['id'])
        )
    else:
        await message.answer(
            "📊 Qaysi guruh uchun hisobot?",
            reply_markup=groups_list_keyboard(groups, "repgrp")
        )


@router.callback_query(F.data.startswith("repgrp_"))
async def report_group_cb(callback: CallbackQuery):
    user_id  = callback.from_user.id
    if not can_see_reports(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("repgrp_", ""))
    group    = get_group_by_id(group_id)
    if not group:
        await callback.answer("❌ Guruh topilmadi")
        return
    await callback.message.edit_text(
        f"📊 HISOBOTLAR\n🏫 {group['name']}\n\nTurni tanlang:",
        reply_markup=report_type_keyboard(group_id)
    )


@router.callback_query(F.data.startswith("greport_"))
async def greport_cb(callback: CallbackQuery):
    user_id  = callback.from_user.id
    if not can_see_reports(user_id):
        await callback.answer("❌ Ruxsat yo'q")
        return
    group_id = int(callback.data.replace("greport_", ""))
    group    = get_group_by_id(group_id)
    await callback.message.edit_text(
        f"📊 HISOBOTLAR\n🏫 {group['name']}\n\nTurni tanlang:",
        reply_markup=report_type_keyboard(group_id)
    )


@router.callback_query(F.data.startswith("report_daily_"))
async def report_daily_cb(callback: CallbackQuery):
    if not can_see_reports(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q"); return
    group_id  = int(callback.data.replace("report_daily_", ""))
    today_str = date.today().strftime("%Y-%m-%d")
    if not is_attendance_done(today_str, group_id):
        await callback.answer("⚠️ Bugun davomat hali qilinmagan!", show_alert=True); return
    group = get_group_by_id(group_id)
    await callback.answer("⏳ Tayyorlanmoqda...")
    fp = generate_daily_excel(today_str, group_id)
    await callback.message.answer_document(
        FSInputFile(fp),
        caption=f"📅 Kunlik davomat\n🏫 {group['name']}\n📅 {date.today().strftime('%d.%m.%Y')}"
    )


@router.callback_query(F.data.startswith("report_weekly_"))
async def report_weekly_cb(callback: CallbackQuery):
    if not can_see_reports(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q"); return
    group_id = int(callback.data.replace("report_weekly_", ""))
    today    = date.today()
    start    = today - timedelta(days=today.weekday())
    end      = start + timedelta(days=5)
    group    = get_group_by_id(group_id)
    await callback.answer("⏳ Tayyorlanmoqda...")
    fp = generate_weekly_excel(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"), group_id)
    await callback.message.answer_document(
        FSInputFile(fp),
        caption=f"📊 Haftalik davomat\n🏫 {group['name']}\n"
                f"📅 {start.strftime('%d.%m.%Y')} — {end.strftime('%d.%m.%Y')}"
    )


@router.callback_query(F.data.startswith("report_monthly_"))
async def report_monthly_cb(callback: CallbackQuery):
    if not can_see_reports(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q"); return
    group_id = int(callback.data.replace("report_monthly_", ""))
    await callback.message.edit_text(
        "📈 Oylik hisobot — Oyni tanlang:",
        reply_markup=month_selection_keyboard(date.today().year, group_id)
    )


@router.callback_query(F.data.startswith("report_yearly_"))
async def report_yearly_cb(callback: CallbackQuery):
    if not can_see_reports(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q"); return
    group_id = int(callback.data.replace("report_yearly_", ""))
    await callback.message.edit_text(
        "📆 Yillik hisobot — Yilni tanlang:",
        reply_markup=year_selection_keyboard(group_id)
    )


@router.callback_query(F.data.startswith("month_"))
async def month_selected_cb(callback: CallbackQuery):
    if not can_see_reports(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q"); return
    parts    = callback.data.split("_")
    year     = int(parts[1])
    month    = int(parts[2])
    group_id = int(parts[3]) if len(parts) > 3 else None
    if not group_id:
        await callback.answer("❌ Guruh ID topilmadi"); return
    group = get_group_by_id(group_id)
    await callback.answer("⏳ Tayyorlanmoqda...")
    fp = generate_monthly_excel(year, month, group_id)
    await callback.message.answer_document(
        FSInputFile(fp),
        caption=f"📈 Oylik davomat\n🏫 {group['name']}\n📅 {OY_NOMLARI[month-1]} {year}"
    )


@router.callback_query(F.data.startswith("year_"))
async def year_changed_cb(callback: CallbackQuery):
    parts    = callback.data.split("_")
    year     = int(parts[1])
    group_id = int(parts[2]) if len(parts) > 2 else None
    await callback.message.edit_text(
        "📈 Oylik hisobot — Oyni tanlang:",
        reply_markup=month_selection_keyboard(year, group_id)
    )


@router.callback_query(F.data.startswith("yearly_"))
async def yearly_selected_cb(callback: CallbackQuery):
    if not can_see_reports(callback.from_user.id):
        await callback.answer("❌ Ruxsat yo'q"); return
    parts    = callback.data.split("_")
    year     = int(parts[1])
    group_id = int(parts[2]) if len(parts) > 2 else None
    if not group_id:
        await callback.answer("❌ Guruh ID topilmadi"); return
    group = get_group_by_id(group_id)
    await callback.answer("⏳ Tayyorlanmoqda...")
    fp = generate_yearly_excel(year, group_id)
    await callback.message.answer_document(
        FSInputFile(fp),
        caption=f"📆 Yillik davomat\n🏫 {group['name']}\n📅 {year} yil"
    )


# =====================================================
# SOZLAMALAR
# =====================================================
@router.message(F.text == "⚙️ Sozlamalar")
async def menu_settings(message: Message):
    user_id = message.from_user.id
    log_user(user_id, message.from_user.username or "", message.from_user.full_name or "")
    admin = get_admin_by_id(user_id)

    if is_super_admin(user_id):
        s = get_bot_stats()
        text = (
            f"⚙️ BOT SOZLAMALARI\n\n"
            f"👑 Rol: Bosh Admin\n"
            f"🆔 ID: <code>{user_id}</code>\n\n"
            f"📊 Statistika:\n"
            f"  👥 Foydalanuvchilar: {s['users']}\n"
            f"  🏫 Guruhlar: {s['groups']}\n"
            f"  👨‍🎓 O'quvchilar: {s['students']}\n"
            f"  👤 Adminlar: {s['admins']}\n\n"
            f"📋 Buyruqlar:\n"
            f"/addkurator — Kurator qo'shish\n"
            f"/removekurator [ID] — Kurator o'chirish\n"
            f"/groups — Barcha guruhlar\n"
            f"/users — Foydalanuvchilar\n"
            f"/stats — Statistika\n"
        )
    elif is_kurator(user_id):
        groups = get_kurator_groups(user_id)
        text = (
            f"⚙️ SOZLAMALAR\n\n"
            f"👨‍🏫 Rol: Kurator\n"
            f"🆔 ID: <code>{user_id}</code>\n"
            f"👤 Ism: {admin['full_name'] if admin else '—'}\n"
            f"🏫 Guruhlaringiz: {len(groups)} ta\n\n"
            f"📋 Buyruqlar:\n"
            f"/newgroup — Yangi guruh\n"
            f"/addstudent — O'quvchi qo'shish\n"
            f"/addsardar — Sardor qo'shish\n"
            f"/davomat — Davomat qilish\n"
            f"/report — Hisobot olish\n"
        )
    elif is_sardar(user_id):
        group = get_sardar_group(user_id)
        text = (
            f"⚙️ SOZLAMALAR\n\n"
            f"👨‍🎓 Rol: Guruh sardori\n"
            f"🆔 ID: <code>{user_id}</code>\n"
            f"👤 Ism: {admin['full_name'] if admin else '—'}\n"
            f"🏫 Guruh: {group['name'] if group else 'Biriktirilmagan'}\n\n"
            f"📋 Buyruqlar:\n"
            f"/davomat — Davomat qilish\n"
            f"/mystudents — O'quvchilar\n"
            f"/report — Hisobot olish\n"
        )
    else:
        text = "❌ Tizimda ro'yxatdan o'tmagansiz."
    await message.answer(text, parse_mode="HTML")


# =====================================================
# GURUHNI O'CHIRISH VA NOMINI O'ZGARTIRISH
# =====================================================
@router.callback_query(F.data.startswith("gdelete_"))
async def gdelete_cb(callback: CallbackQuery):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q"); return
    group_id = int(callback.data.replace("gdelete_", ""))
    group    = get_group_by_id(group_id)
    await callback.message.edit_text(
        f"⚠️ Rostdan ham <b>{group['name']}</b> guruhini o'chirmoqchimisiz?\n"
        f"Bu amalni qaytarib bo'lmaydi!",
        parse_mode="HTML",
        reply_markup=confirm_keyboard("delgrp", str(group_id))
    )


@router.callback_query(F.data.startswith("confirm_yes_delgrp_"))
async def confirm_delete_group(callback: CallbackQuery):
    group_id = int(callback.data.replace("confirm_yes_delgrp_", ""))
    group    = get_group_by_id(group_id)
    delete_group(group_id)
    await callback.message.edit_text(f"✅ {group['name']} guruh o'chirildi.")


@router.callback_query(F.data == "confirm_no")
async def confirm_no_cb(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer("❌ Bekor qilindi")


@router.callback_query(F.data.startswith("grename_"))
async def grename_cb(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    if not can_manage_group(user_id):
        await callback.answer("❌ Ruxsat yo'q"); return
    group_id = int(callback.data.replace("grename_", ""))
    group    = get_group_by_id(group_id)
    await state.set_state(RenameGroupStates.waiting_name)
    await state.update_data(group_id=group_id)
    await callback.message.edit_text(
        f"✏️ GURUH NOMINI O'ZGARTIRISH\n\n"
        f"Joriy nom: {group['name']}\n\n"
        f"Yangi nomini kiriting:\n❌ Bekor: /cancel"
    )


@router.message(RenameGroupStates.waiting_name)
async def process_rename(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/cancel"):
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=get_main_menu(message.from_user.id))
        return
    new_name = message.text.strip()
    if len(new_name) < 2:
        await message.answer("❌ Nom juda qisqa!")
        return
    data     = await state.get_data()
    group_id = data['group_id']
    rename_group(group_id, new_name)
    await state.clear()
    await message.answer(
        f"✅ Guruh nomi o'zgartirildi: {new_name}",
        reply_markup=get_main_menu(message.from_user.id)
    )


# =====================================================
# UTILITY CALLBACKS
# =====================================================
@router.callback_query(F.data == "noop")
async def noop_cb(callback: CallbackQuery):
    await callback.answer()


@router.callback_query(F.data == "cancel_action")
async def cancel_action_cb(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.delete()
    await callback.answer("❌ Bekor qilindi")
