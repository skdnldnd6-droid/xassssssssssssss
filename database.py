"""Ma'lumotlar bazasi - SQLite"""
import sqlite3
from datetime import datetime
from config import DATABASE_PATH, SUPER_ADMIN_ID, ROLE_SUPER_ADMIN


def get_db():
    """Database ulanishini qaytarish"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Ma'lumotlar bazasini yaratish"""
    conn = get_db()
    cursor = conn.cursor()

    # Foydalanuvchilar jadvali (botga kirganlar)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL UNIQUE,
            username TEXT,
            full_name TEXT,
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Adminlar jadvali
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER NOT NULL UNIQUE,
            username TEXT,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            is_super INTEGER DEFAULT 0,
            added_by INTEGER,
            group_id INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Guruhlar jadvali
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            kurator_id INTEGER NOT NULL,
            sardar_id INTEGER,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (kurator_id) REFERENCES admins(telegram_id)
        )
    """)

    # O'quvchilar jadvali
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            group_id INTEGER NOT NULL,
            is_active INTEGER DEFAULT 1,
            added_by INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES groups(id)
        )
    """)

    # Davomat jadvali
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            group_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL,
            reason TEXT,
            marked_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (group_id) REFERENCES groups(id),
            UNIQUE(student_id, date)
        )
    """)

    conn.commit()

    # Bosh adminni qo'shish (avtomatik)
    cursor.execute("SELECT telegram_id FROM admins WHERE telegram_id = ?", (SUPER_ADMIN_ID,))
    if not cursor.fetchone():
        cursor.execute(
            """INSERT INTO admins (telegram_id, full_name, role, is_super, added_by)
               VALUES (?, ?, ?, 1, NULL)""",
            (SUPER_ADMIN_ID, "Bosh Admin", ROLE_SUPER_ADMIN)
        )
        conn.commit()

    conn.close()


# ============= Foydalanuvchi funksiyalari =============
def log_user(telegram_id: int, username: str, full_name: str):
    """Foydalanuvchini bazaga yozish yoki yangilash"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (telegram_id, username, full_name)
        VALUES (?, ?, ?)
        ON CONFLICT(telegram_id) DO UPDATE SET
            username = excluded.username,
            full_name = excluded.full_name,
            last_seen = CURRENT_TIMESTAMP
    """, (telegram_id, username, full_name))
    conn.commit()
    conn.close()


def get_all_users():
    """Barcha foydalanuvchilarni olish"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users ORDER BY first_seen DESC")
    users = cursor.fetchall()
    conn.close()
    return users


def get_users_count() -> int:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    conn.close()
    return count


# ============= Admin funksiyalari =============
def get_admin_by_id(telegram_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admins WHERE telegram_id = ?", (telegram_id,))
    admin = cursor.fetchone()
    conn.close()
    return admin


def is_admin_in_db(telegram_id: int) -> bool:
    return get_admin_by_id(telegram_id) is not None


def is_super_admin(telegram_id: int) -> bool:
    return telegram_id == SUPER_ADMIN_ID


def is_kurator(telegram_id: int) -> bool:
    admin = get_admin_by_id(telegram_id)
    return admin is not None and admin["role"] == "Kurator"


def is_sardar(telegram_id: int) -> bool:
    admin = get_admin_by_id(telegram_id)
    return admin is not None and admin["role"] == "Guruh sardori"


def get_admin_role(telegram_id: int) -> str:
    admin = get_admin_by_id(telegram_id)
    return admin["role"] if admin else "Noma'lum"


def get_all_admins():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admins ORDER BY is_super DESC, role, created_at")
    admins = cursor.fetchall()
    conn.close()
    return admins


def get_kuratorlar():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admins WHERE role = 'Kurator' ORDER BY created_at")
    result = cursor.fetchall()
    conn.close()
    return result


def get_sardorlar():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM admins WHERE role = 'Guruh sardori' ORDER BY created_at")
    result = cursor.fetchall()
    conn.close()
    return result


def add_kurator(telegram_id: int, full_name: str, username: str, added_by: int) -> bool:
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO admins (telegram_id, username, full_name, role, is_super, added_by)
               VALUES (?, ?, ?, 'Kurator', 0, ?)""",
            (telegram_id, username, full_name, added_by)
        )
        conn.commit()
        success = cursor.rowcount > 0
    except Exception:
        success = False
    conn.close()
    return success


def add_sardar(telegram_id: int, full_name: str, username: str, group_id: int, added_by: int) -> bool:
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO admins (telegram_id, username, full_name, role, is_super, added_by, group_id)
               VALUES (?, ?, ?, 'Guruh sardori', 0, ?, ?)""",
            (telegram_id, username, full_name, added_by, group_id)
        )
        # Guruhning sardorini ham yangilash
        cursor.execute(
            "UPDATE groups SET sardar_id = ? WHERE id = ?",
            (telegram_id, group_id)
        )
        conn.commit()
        success = cursor.rowcount > 0
    except Exception:
        success = False
    conn.close()
    return success


def remove_admin_by_id(telegram_id: int) -> bool:
    """Adminni o'chirish (super admin emas bo'lsa)"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM admins WHERE telegram_id = ? AND is_super = 0", (telegram_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def update_admin_name(telegram_id: int, full_name: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE admins SET full_name = ? WHERE telegram_id = ?", (full_name, telegram_id))
    conn.commit()
    conn.close()


# ============= Guruh funksiyalari =============
def create_group(name: str, kurator_id: int) -> int:
    """Yangi guruh yaratish, ID qaytaradi"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO groups (name, kurator_id) VALUES (?, ?)",
        (name, kurator_id)
    )
    conn.commit()
    group_id = cursor.lastrowid
    conn.close()
    return group_id


def get_all_groups():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT g.*, 
               a1.full_name AS kurator_name,
               a2.full_name AS sardar_name
        FROM groups g
        LEFT JOIN admins a1 ON g.kurator_id = a1.telegram_id
        LEFT JOIN admins a2 ON g.sardar_id = a2.telegram_id
        WHERE g.is_active = 1
        ORDER BY g.created_at
    """)
    groups = cursor.fetchall()
    conn.close()
    return groups


def get_group_by_id(group_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT g.*, 
               a1.full_name AS kurator_name,
               a2.full_name AS sardar_name
        FROM groups g
        LEFT JOIN admins a1 ON g.kurator_id = a1.telegram_id
        LEFT JOIN admins a2 ON g.sardar_id = a2.telegram_id
        WHERE g.id = ?
    """, (group_id,))
    group = cursor.fetchone()
    conn.close()
    return group


def get_kurator_groups(kurator_id: int):
    """Kuratorning guruhlarini olish"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT g.*, 
               a2.full_name AS sardar_name
        FROM groups g
        LEFT JOIN admins a2 ON g.sardar_id = a2.telegram_id
        WHERE g.kurator_id = ? AND g.is_active = 1
        ORDER BY g.created_at
    """, (kurator_id,))
    groups = cursor.fetchall()
    conn.close()
    return groups


def get_sardar_group(sardar_id: int):
    """Sardorning guruhini olish"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT g.*, a.full_name AS kurator_name
        FROM groups g
        LEFT JOIN admins a ON g.kurator_id = a.telegram_id
        WHERE g.sardar_id = ? AND g.is_active = 1
    """, (sardar_id,))
    group = cursor.fetchone()
    conn.close()
    return group


def delete_group(group_id: int) -> bool:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE groups SET is_active = 0 WHERE id = ?", (group_id,))
    conn.commit()
    success = cursor.rowcount > 0
    conn.close()
    return success


def rename_group(group_id: int, new_name: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE groups SET name = ? WHERE id = ?", (new_name, group_id))
    conn.commit()
    conn.close()


# ============= O'quvchi funksiyalari =============
def add_student(full_name: str, group_id: int, added_by: int) -> int:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO students (full_name, group_id, added_by) VALUES (?, ?, ?)",
        (full_name, group_id, added_by)
    )
    conn.commit()
    student_id = cursor.lastrowid
    conn.close()
    return student_id


def remove_student(student_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE students SET is_active = 0 WHERE id = ?", (student_id,))
    conn.commit()
    conn.close()


def get_group_students(group_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM students WHERE group_id = ? AND is_active = 1 ORDER BY full_name",
        (group_id,)
    )
    students = cursor.fetchall()
    conn.close()
    return students


def get_all_students():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, g.name AS group_name 
        FROM students s 
        LEFT JOIN groups g ON s.group_id = g.id
        WHERE s.is_active = 1 
        ORDER BY g.name, s.full_name
    """)
    students = cursor.fetchall()
    conn.close()
    return students


def get_student_by_id(student_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    student = cursor.fetchone()
    conn.close()
    return student


def get_students_count_by_group(group_id: int) -> int:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM students WHERE group_id = ? AND is_active = 1",
        (group_id,)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count


# ============= Davomat funksiyalari =============
def mark_attendance(student_id: int, group_id: int, date_str: str, status: str, reason: str, marked_by: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO attendance (student_id, group_id, date, status, reason, marked_by)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (student_id, group_id, date_str, status, reason, marked_by))
    conn.commit()
    conn.close()


def get_attendance_by_date(date_str: str, group_id: int = None):
    conn = get_db()
    cursor = conn.cursor()
    if group_id:
        cursor.execute("""
            SELECT a.*, s.full_name 
            FROM attendance a 
            JOIN students s ON a.student_id = s.id 
            WHERE a.date = ? AND a.group_id = ? AND s.is_active = 1
            ORDER BY s.full_name
        """, (date_str, group_id))
    else:
        cursor.execute("""
            SELECT a.*, s.full_name, g.name AS group_name
            FROM attendance a 
            JOIN students s ON a.student_id = s.id
            JOIN groups g ON a.group_id = g.id
            WHERE a.date = ? AND s.is_active = 1
            ORDER BY g.name, s.full_name
        """, (date_str,))
    records = cursor.fetchall()
    conn.close()
    return records


def get_attendance_range(start_date: str, end_date: str, group_id: int = None):
    conn = get_db()
    cursor = conn.cursor()
    if group_id:
        cursor.execute("""
            SELECT a.*, s.full_name 
            FROM attendance a 
            JOIN students s ON a.student_id = s.id 
            WHERE a.date >= ? AND a.date <= ? AND a.group_id = ? AND s.is_active = 1
            ORDER BY a.date, s.full_name
        """, (start_date, end_date, group_id))
    else:
        cursor.execute("""
            SELECT a.*, s.full_name, g.name AS group_name
            FROM attendance a 
            JOIN students s ON a.student_id = s.id
            JOIN groups g ON a.group_id = g.id
            WHERE a.date >= ? AND a.date <= ? AND s.is_active = 1
            ORDER BY a.date, g.name, s.full_name
        """, (start_date, end_date))
    records = cursor.fetchall()
    conn.close()
    return records


def is_attendance_done(date_str: str, group_id: int) -> bool:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COUNT(*) FROM attendance WHERE date = ? AND group_id = ?",
        (date_str, group_id)
    )
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0


def get_bot_stats():
    """Bot statistikasi"""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM admins WHERE is_super = 0")
    total_admins = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM groups WHERE is_active = 1")
    total_groups = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM students WHERE is_active = 1")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(DISTINCT date) FROM attendance")
    total_attendance_days = cursor.fetchone()[0]

    conn.close()
    return {
        "users": total_users,
        "admins": total_admins,
        "groups": total_groups,
        "students": total_students,
        "attendance_days": total_attendance_days
    }
