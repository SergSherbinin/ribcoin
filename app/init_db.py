import sqlite3

DB_PATH = 'bot.db'

# Глобальные соединения — создаются один раз при запуске
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

def init_db():
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            user_id TEXT,
            order_id TEXT,
            Наименование TEXT,
            "Количество, кг" TEXT,
            "Дата и время" TEXT,
            Телефон TEXT,
            Имя TEXT,
            Адрес TEXT,
            status TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS temp_orders (
            user_id TEXT PRIMARY KEY,
            key TEXT,
            value TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cart (
            user_id TEXT,
            name TEXT,
            quantity REAL,
            PRIMARY KEY (user_id, name)
        )
    ''')

    conn.commit()

init_db()

# === Основные методы ===

def get_temp_data(user_id):
    cursor.execute('SELECT key, value FROM temp_orders WHERE user_id = ?', (user_id,))
    rows = cursor.fetchall()
    return {row['key']: row['value'] for row in rows} if rows else {}

def set_temp_data(user_id, key, value):
    cursor.execute('INSERT OR REPLACE INTO temp_orders (user_id, key, value) VALUES (?, ?, ?)',
                   (user_id, key, str(value)))
    conn.commit()

def clear_temp_data(user_id):
    cursor.execute('DELETE FROM temp_orders WHERE user_id = ?', (user_id,))
    conn.commit()

def add_order(order_data):
    cursor.execute('''
        INSERT INTO orders (
            date, user_id, order_id, Наименование, "Количество, кг",
            "Дата и время", Телефон, Имя, Адрес, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        order_data['date'], order_data['user_id'], order_data['order_id'],
        order_data['Наименование'], order_data['Количество, кг'],
        order_data['Дата и время'], order_data['Телефон'],
        order_data['Имя'], order_data['Адрес'], order_data['status']
    ))
    conn.commit()

def get_cart(user_id):
    cursor.execute('SELECT name, quantity FROM cart WHERE user_id = ?', (user_id,))
    return [{'name': row['name'], 'quantity': row['quantity']} for row in cursor.fetchall()]

def clear_cart(user_id):
    cursor.execute('DELETE FROM cart WHERE user_id = ?', (user_id,))
    conn.commit()
