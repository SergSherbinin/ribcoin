"""
Инициализация и обновление базы данных fish.db с системой версий
"""

import sqlite3
from app.products import PRODUCTS, CATEGORIES

DB_PATH = 'fish.db'
DB_VERSION = 1  # Версия схемы БД

def get_db_connection():
    """Получить подключение к БД"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def get_db_version():
    """Получить текущую версию БД"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT version FROM db_meta LIMIT 1")
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else 0
    except:
        return 0

def set_db_version(version):
    """Установить версию БД"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM db_meta")
    cursor.execute("INSERT INTO db_meta (version) VALUES (?)", (version,))
    conn.commit()
    conn.close()

def create_meta_table():
    """Создать таблицу метаданных БД"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS db_meta (
            id INTEGER PRIMARY KEY,
            version INTEGER NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

def create_initial_tables():
    """Создать начальные таблицы"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Таблица категорий
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        )
    ''')
    print("  ✅ Таблица categories создана")

    # 2. Таблица продуктов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category_id INTEGER NOT NULL,
            price_per_kg REAL NOT NULL,
            stock INTEGER DEFAULT 1,
            attribute INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
        )
    ''')
    print("  ✅ Таблица products создана")

    # Теперь создаем индексы ПОСЛЕ создания таблиц
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_category ON products(category_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_name ON products(name)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_products_stock ON products(stock)')
    print("  ✅ Индексы созданы")

    conn.commit()
    conn.close()
    print("✅ Начальные таблицы созданы")

def populate_initial_data():
    """Заполнить БД начальными данными"""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Проверяем, есть ли уже данные
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    
    if count > 0:
        conn.close()
        print("ℹ️  Данные уже в БД, пропускаем добавление")
        return

    print("  Добавляю категории и товары...")
    
    # Добавляем категории
    for cat_id, cat_name in CATEGORIES.items():
        cursor.execute(
            "INSERT OR IGNORE INTO categories (id, name) VALUES (?, ?)",
            (cat_id, cat_name)
        )

    # Добавляем товары
    for product_name, data in PRODUCTS.items():
        cursor.execute(
            """INSERT OR IGNORE INTO products (name, category_id, price_per_kg, stock, attribute)
               VALUES (?, ?, ?, ?, ?)""",
            (
                product_name,
                data['category'],
                data['price'],
                1 if data['stock'] else 0,
                1 if data['attribute'] is True else (0 if data['attribute'] is False else None)
            )
        )

    conn.commit()
    conn.close()
    print("✅ Начальные данные загружены")

def migrate_v0_to_v1():
    """Миграция с версии 0 на версию 1"""
    print("📦 Выполняю миграцию v0 -> v1...")
    
    try:
        create_initial_tables()
        populate_initial_data()
        set_db_version(1)
        
        print("✅ Миграция v0 -> v1 успешно завершена")
    except Exception as e:
        print(f"❌ Ошибка при миграции: {e}")
        raise

def init_database():
    """Инициализация или обновление базы данных"""
    
    try:
        # Создаем таблицу метаданных
        create_meta_table()
        
        # Получаем текущую версию БД
        current_version = get_db_version()
        
        print(f"📊 Текущая версия БД: {current_version}")
        print(f"📊 Требуемая версия БД: {DB_VERSION}")
        
        # Выполняем необходимые миграции
        if current_version < 1:
            migrate_v0_to_v1()
        
        if current_version == DB_VERSION:
            print("✅ БД актуальна, обновление не требуется")
        else:
            print(f"⚠️  БД обновлена с версии {current_version} на версию {DB_VERSION}")
    
    except Exception as e:
        print(f"❌ Критическая ошибка при инициализации БД: {e}")
        raise

def update_product_in_db(product_name, stock=None, price=None, attribute=None):
    """Обновить товар в БД"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if stock is not None:
            updates.append("stock = ?")
            params.append(1 if stock else 0)
        
        if price is not None:
            updates.append("price_per_kg = ?")
            params.append(float(price))
        
        if attribute is not None:
            updates.append("attribute = ?")
            params.append(1 if attribute is True else (0 if attribute is False else None))
        
        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(product_name)
            
            query = f"UPDATE products SET {', '.join(updates)} WHERE name = ?"
            cursor.execute(query, params)
            conn.commit()
        
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Ошибка при обновлении товара: {e}")
        return False

def get_products_needing_update():
    """Получить товары, которые нужно обновить из products.py"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT name, stock, attribute FROM products")
        db_products = {row['name']: (row['stock'], row['attribute']) for row in cursor.fetchall()}
        conn.close()
        
        updates_needed = []
        
        for product_name, data in PRODUCTS.items():
            db_stock = 1 if data['stock'] else 0
            db_attr = 1 if data['attribute'] is True else (0 if data['attribute'] is False else None)
            
            if product_name not in db_products:
                updates_needed.append(('add', product_name, data))
            else:
                current_stock, current_attr = db_products[product_name]
                if current_stock != db_stock or current_attr != db_attr:
                    updates_needed.append(('update', product_name, data))
        
        return updates_needed
    except Exception as e:
        print(f"❌ Ошибка при проверке обновлений: {e}")
        return []

def sync_products_from_file():
    """Синхронизировать товары из products.py с БД"""
    try:
        updates = get_products_needing_update()
        
        if not updates:
            print("✅ Товары синхронизированы, обновления не требуются")
            return
        
        print(f"🔄 Обнаружено изменений: {len(updates)}")
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        for action, product_name, data in updates:
            if action == 'add':
                print(f"  ➕ Добавляю: {product_name}")
                cursor.execute(
                    """INSERT INTO products (name, category_id, price_per_kg, stock, attribute)
                       VALUES (?, ?, ?, ?, ?)""",
                    (
                        product_name,
                        data['category'],
                        data['price'],
                        1 if data['stock'] else 0,
                        1 if data['attribute'] is True else (0 if data['attribute'] is False else None)
                    )
                )
            elif action == 'update':
                print(f"  ✏️  Обновляю: {product_name}")
                cursor.execute(
                    """UPDATE products 
                       SET category_id = ?, price_per_kg = ?, stock = ?, attribute = ?, updated_at = CURRENT_TIMESTAMP
                       WHERE name = ?""",
                    (
                        data['category'],
                        data['price'],
                        1 if data['stock'] else 0,
                        1 if data['attribute'] is True else (0 if data['attribute'] is False else None),
                        product_name
                    )
                )
        
        conn.commit()
        conn.close()
        print("✅ Товары успешно синхронизированы")
        
        return True
    except Exception as e:
        print(f"❌ Ошибка при синхронизации товаров: {e}")
        return False

if __name__ == "__main__":
    init_database()
    sync_products_from_file()
