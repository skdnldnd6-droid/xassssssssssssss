# 📋 Davomat Bot — Professional versiya

Telegram orqali maktab/guruh davomatini boshqarish uchun bot.

---

## 🏗 Tizim tuzilmasi

```
Bosh Admin (siz)
    ├── Kurator 1
    │     ├── Guruh: 11-A
    │     │     ├── Guruh sardori
    │     │     └── O'quvchilar (davomat)
    │     └── Guruh: 11-B
    └── Kurator 2
          └── Guruh: IT-22
```

---

## 👑 Rollar va vakolatlar

| Rol | Vakolatlar |
|-----|-----------|
| **Bosh Admin** | Hamma narsani boshqaradi, Kurator qo'shadi/o'chiradi, barcha hisobotlarni ko'radi |
| **Kurator** | Guruh yaratadi, Guruh sardori qo'shadi, o'quvchi qo'shadi/o'chiradi, hisobot oladi |
| **Guruh sardori** | Davomatni belgilaydi (keldi/kelmadi/sababli), hisobot oladi |

---

## 🚀 Ishga tushirish

1. **Bot tokenini `.env` ga yozing:**
```
BOT_TOKEN=8864217708:AAGle69CqSrQPArLjqA1bZppP5dh-tJS7Uk
```

2. **Kutubxonalarni o'rnatish:**
```bash
pip install -r requirements.txt
```

3. **Botni ishga tushirish:**
```bash
python main.py
```

---

## 📋 Buyruqlar

### 👑 Bosh Admin
- `/start` — Asosiy menyu
- `/addkurator` — Kurator qo'shish
- `/removekurator [ID]` — Kurator o'chirish
- `/groups` — Barcha guruhlar
- `/users` — Botga kirgan foydalanuvchilar
- `/stats` — Statistika
- `/admins` — Adminlar ro'yxati

### 👨‍🏫 Kurator
- `/start` — Asosiy menyu
- `/newgroup` — Yangi guruh yaratish
- `/mygroups` — Mening guruhlarim
- `/addstudent` — O'quvchi qo'shish
- `/addsardar` — Guruh sardori qo'shish
- `/report` — Hisobot olish
- `/cancel` — Bekor qilish

### 👨‍🎓 Guruh sardori
- `/start` — Asosiy menyu
- `/davomat` — Davomat qilish
- `/mystudents` — O'quvchilar ro'yxati
- `/report` — Hisobot olish
- `/cancel` — Bekor qilish

---

## 📊 Excel hisobotlar

- **Kunlik** — Bugungi davomat (o'quvchi nomi, holati, sababi)
- **Haftalik** — 1 haftalik jadval (har kun ustun)
- **Oylik** — 1 oylik jadval (har kun ustun, ranglar bilan)
- **Yillik** — 12 varaqli Excel: umumiy + har oy alohida

---

## 🗄 Database (SQLite)

- `users` — Botga kirgan foydalanuvchilar
- `admins` — Kuratorlar va Guruh sardorlari
- `groups` — Guruhlar
- `students` — O'quvchilar
- `attendance` — Davomat yozuvlari

---

## ⚙️ Konfiguratsiya (`config.py`)

```python
SUPER_ADMIN_ID = 8046783775      # Bosh admin Telegram ID
BOT_TOKEN = "..."                 # Bot tokeni
OQUV_KUNLARI = [0,1,2,3,4,5]    # Dushanba-Shanba
```
