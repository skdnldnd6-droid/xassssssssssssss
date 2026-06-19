"""Bot konfiguratsiyasi"""
import os
from dotenv import load_dotenv

load_dotenv()

# Bot Token
BOT_TOKEN = os.getenv("BOT_TOKEN", "8864217708:AAGle69CqSrQPArLjqA1bZppP5dh-tJS7Uk")

# Bosh Admin ID (o'zgarmas)
SUPER_ADMIN_ID = 8046783775

# Database
DATABASE_PATH = os.getenv("DATABASE_PATH", "davomat.db")

# O'quv kunlari (Dushanba=0 ... Shanba=5, Yakshanba=6)
OQUV_KUNLARI = [0, 1, 2, 3, 4, 5]  # Dushanba-Shanba

KUN_NOMLARI = {
    0: "Dushanba",
    1: "Seshanba",
    2: "Chorshanba",
    3: "Payshanba",
    4: "Juma",
    5: "Shanba",
    6: "Yakshanba"
}

OY_NOMLARI = [
    "Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
    "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr"
]

# Rollar
ROLE_SUPER_ADMIN = "Bosh Admin"
ROLE_KURATOR = "Kurator"
ROLE_SARDAR = "Guruh sardori"
