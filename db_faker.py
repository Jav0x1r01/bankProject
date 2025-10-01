import psycopg2
from faker import Faker
import random
from datetime import datetime, timedelta

# Ma'lumotlar bazasiga ulanish sozlamalari (o'zingiznikiga moslang)
DB_CONFIG = {
    'dbname': 'bankproject',
    'user': 'postgres',
    'password': '1',
    'host': 'localhost',
    'port': '5432'
}

# Faker obyektini yaratish (o'zbekcha ma'lumotlar uchun 'uz_UZ')
fake = Faker('uz_UZ')

# Generatsiya qilinadigan ma'lumotlar soni
CLIENTS_COUNT = 100_000
ACCOUNTS_COUNT = 150_000
TRANSACTIONS_COUNT = 750_000 # Jami 1,000,000

# O'zbekiston viloyatlari ro'yxati
REGIONS = [
    "Toshkent shahri", "Toshkent viloyati", "Andijon viloyati", "Buxoro viloyati",
    "Farg'ona viloyati", "Jizzax viloyati", "Xorazm viloyati", "Namangan viloyati",
    "Navoiy viloyati", "Qashqadaryo viloyati", "Samarqand viloyati", "Sirdaryo viloyati",
    "Surxondaryo viloyati", "Qoraqalpog'iston Respublikasi"
]

def generate_data():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        print("Ma'lumotlar bazasiga muvaffaqiyatli ulanildi.")

        # -- 1. Mijozlarni (Clients) generatsiya qilish --
        print(f"{CLIENTS_COUNT} ta mijoz generatsiya qilinmoqda...")
        clients = []
        for _ in range(CLIENTS_COUNT):
            name = fake.name()
            birth_date = fake.date_of_birth(minimum_age=18, maximum_age=70)
            region = random.choice(REGIONS)
            clients.append((name, birth_date, region))

        # Ma'lumotlarni bazaga yozish
        cur.executemany("INSERT INTO Clients (name, birth_date, region) VALUES (%s, %s, %s)", clients)
        print("Mijozlar muvaffaqiyatli qo'shildi.")

        # -- 2. Hisobraqamlarni (Accounts) generatsiya qilish --
        print(f"{ACCOUNTS_COUNT} ta hisobraqam generatsiya qilinmoqda...")
        # Yaratilgan mijozlarning ID'larini olish
        cur.execute("SELECT id FROM Clients")
        client_ids = [row[0] for row in cur.fetchall()]
        
        accounts = []
        for _ in range(ACCOUNTS_COUNT):
            client_id = random.choice(client_ids)
            balance = round(random.uniform(0, 100_000_000), 2)
            open_date = fake.date_between(start_date='-10y', end_date='today')
            accounts.append((client_id, balance, open_date))

        cur.executemany("INSERT INTO Accounts (client_id, balance, open_date) VALUES (%s, %s, %s)", accounts)
        print("Hisobraqamlar muvaffaqiyatli qo'shildi.")

        # -- 3. Tranzaksiyalarni (Transactions) generatsiya qilish --
        print(f"{TRANSACTIONS_COUNT} ta tranzaksiya generatsiya qilinmoqda...")
        # Yaratilgan hisobraqamlarning ID'larini olish
        cur.execute("SELECT id FROM Accounts")
        account_ids = [row[0] for row in cur.fetchall()]
        
        transactions = []
        for _ in range(TRANSACTIONS_COUNT):
            account_id = random.choice(account_ids)
            amount = round(random.uniform(1000, 5_000_000), 2)
            # Tranzaksiya sanasi hisobraqam ochilgan sanadan keyin bo'lishi kerak
            trans_date = fake.date_between(start_date='-5y', end_date='today')
            trans_type = random.choice(['kirim', 'chiqim']) # 'credit', 'debit'
            transactions.append((account_id, amount, trans_date, trans_type))
            
        cur.executemany("INSERT INTO Transactions (account_id, amount, date, type) VALUES (%s, %s, %s, %s)", transactions)
        print("Tranzaksiyalar muvaffaqiyatli qo'shildi.")

        # O'zgarishlarni saqlash
        conn.commit()

    except psycopg2.Error as e:
        print(f"Xatolik yuz berdi: {e}")
    finally:
        if conn:
            cur.close()
            conn.close()
            print("Baza bilan aloqa uzildi.")

if __name__ == '__main__':
    generate_data()