"""
Работа с JSON файлами и базой данных fish.db
"""

import json
import os
import sqlite3
from datetime import datetime
import uuid


USERS_FILE = 'users.json'
DIALOGS_FILE = 'dialogs.json'
REPORT_FILE = 'report.json'
FISH_DB = 'fish.db'

# ============ ИНИЦИАЛИЗАЦИЯ JSON ФАЙЛОВ ============

def init_files():
    """Инициализация JSON файлов"""
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f, ensure_ascii=False, indent=2)
    
    if not os.path.exists(DIALOGS_FILE):
        with open(DIALOGS_FILE, 'w', encoding='utf-8') as f:
            json.dump({}, f, ensure_ascii=False, indent=2)
    
    if not os.path.exists(REPORT_FILE):
        with open(REPORT_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f, ensure_ascii=False, indent=2)

init_files()

# ============ РАБОТА С ПОЛЬЗОВАТЕЛЯМИ (users.json) ============

def add_user(user_id, first_name):
    """Добавить нового пользователя"""
    users = load_users()
    
    if not any(u['id'] == user_id for u in users):
        user = {
            'id': user_id,
            'first_name': first_name,
            'name': None,
            'phone': None,
            'address': None,
            'date_registration': datetime.now().strftime("%d.%m.%Y")
        }
        users.append(user)
        save_users(users)

def load_users():
    """Загрузить пользователей"""
    try:
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f) or []
    except (FileNotFoundError, json.JSONDecodeError):
        return []

def save_users(users):
    """Сохранить пользователей"""
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def get_user(user_id):
    """Получить пользователя по ID"""
    users = load_users()
    return next((u for u in users if u['id'] == user_id), None)

def update_user_field(user_id, field, value):
    """Обновить поле пользователя"""
    users = load_users()
    for user in users:
        if user['id'] == user_id:
            user[field] = value
            break
    save_users(users)

def update_user_phone(user_id, phone):
    """Обновить телефон"""
    update_user_field(user_id, 'phone', phone)

def update_user_name(user_id, name):
    """Обновить имя"""
    update_user_field(user_id, 'name', name)

def update_user_address(user_id, address):
    """Обновить адрес"""
    update_user_field(user_id, 'address', address)

# ============ РАБОТА С ДИАЛОГАМИ/ЗАКАЗАМИ (dialogs.json) ============

def load_dialogs():
    """Загрузить диалоги"""
    try:
        with open(DIALOGS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f) or {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_dialogs(dialogs):
    """Сохранить диалоги"""
    with open(DIALOGS_FILE, 'w', encoding='utf-8') as f:
        json.dump(dialogs, f, ensure_ascii=False, indent=2)

# ============ СОСТОЯНИЯ ПОЛЬЗОВАТЕЛЕЙ (dialogs.json) ============

class UserState:
    """Управление состоянием пользователя"""
    
    @staticmethod
    def set_state(user_id, state):
        """Установить состояние"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id not in dialogs:
            dialogs[user_id] = {}
        
        if 'meta' not in dialogs[user_id]:
            dialogs[user_id]['meta'] = {}
        
        dialogs[user_id]['meta']['state'] = state
        save_dialogs(dialogs)
    
    @staticmethod
    def get_state(user_id):
        """Получить состояние"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id in dialogs and 'meta' in dialogs[user_id]:
            return dialogs[user_id]['meta'].get('state')
        return None
    
    @staticmethod
    def set_temp_data(user_id, key, value):
        """Установить временные данные"""
        user_id = str(user_id)
        
        dialogs = load_dialogs()
        
        if user_id not in dialogs:
            dialogs[user_id] = {}
        
        if 'meta' not in dialogs[user_id]:
            dialogs[user_id]['meta'] = {}
        
        if 'temp' not in dialogs[user_id]['meta']:
            dialogs[user_id]['meta']['temp'] = {}
        
        dialogs[user_id]['meta']['temp'][key] = value
        save_dialogs(dialogs)
    
    @staticmethod
    def get_temp_data(user_id):
        """Получить все временные данные"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id in dialogs and 'meta' in dialogs[user_id]:
            return dialogs[user_id]['meta'].get('temp', {})
        return {}
    
    @staticmethod
    def get_temp_value(user_id, key):
        """Получить одно временное значение"""
        temp_data = UserState.get_temp_data(user_id)
        return temp_data.get(key)
    
    @staticmethod
    def clear_temp_data(user_id):
        """Очистить временные данные"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id in dialogs and 'meta' in dialogs[user_id]:
            dialogs[user_id]['meta']['temp'] = {}
            save_dialogs(dialogs)

# ============ КОРЗИНА (dialogs.json) ============

class Cart:
    """Управление корзиной"""
    
    @staticmethod
    def add_item(user_id, product_name, quantity, price):
        """Добавить товар в корзину"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id not in dialogs:
            dialogs[user_id] = {}
        
        if 'cart' not in dialogs[user_id]:
            dialogs[user_id]['cart'] = {}
        
        # Если товар уже в корзине - увеличиваем количество
        if product_name in dialogs[user_id]['cart']:
            dialogs[user_id]['cart'][product_name]['quantity'] += quantity
        else:
            dialogs[user_id]['cart'][product_name] = {
                'quantity': quantity,
                'price': price
            }
        
        save_dialogs(dialogs)
    
    @staticmethod
    def get_cart(user_id):
        """Получить корзину"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id in dialogs and 'cart' in dialogs[user_id]:
            return dialogs[user_id]['cart']
        return {}
    
    @staticmethod
    def clear_cart(user_id):
        """Очистить корзину"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        
        if user_id in dialogs:
            dialogs[user_id]['cart'] = {}
            save_dialogs(dialogs)

# ============ ЗАКАЗЫ (dialogs.json) ============

class Order:
    """Управление заказами"""
    
    @staticmethod
    def add_order(user_id, items, phone, name, address, delivery, total, comment=None):
        """Добавить заказ"""
        user_id = str(user_id)
        date_str = datetime.now().strftime("%d.%m.%Y")
        order_id = f"order_id_{uuid.uuid4().int >> 64}"
        
        dialogs = load_dialogs()
        
        # Создаем структуру даты если её нет
        if date_str not in dialogs:
            dialogs[date_str] = {}
        
        # Создаем структуру пользователя если её нет
        if user_id not in dialogs[date_str]:
            dialogs[date_str][user_id] = {}
        
        
        # Добавляем заказ
        dialogs[date_str][user_id][order_id] = {
            'items': items,
            'phone': phone,
            'name': name,
            'address': address,
            'delivery': delivery,
            'total': total,
            'status': 'активный',
            'comment': comment or '', 
        }
        
        save_dialogs(dialogs)
        return order_id
    
    @staticmethod
    def get_orders_by_status(status=None):
        """Получить заказы по статусу"""
        dialogs = load_dialogs()
        orders = []
        
        for date_str, users in dialogs.items():
            # Пропускаем записи с не-датовым ключом
            if not is_date_format(date_str):
                continue
            
            for user_id, user_orders in users.items():
                for order_id, order_data in user_orders.items():
                    if status is None or order_data.get('status') == status:
                        orders.append({
                            'date': date_str,
                            'user_id': int(user_id),
                            'order_id': order_id,
                            **order_data
                        })
        
        return orders
    
    @staticmethod
    def update_order_status(order_id, new_status):
        """Обновить статус заказа"""
        dialogs = load_dialogs()
        
        for date_str, users in dialogs.items():
            if not is_date_format(date_str):
                continue
            
            for user_id, user_orders in users.items():
                if order_id in user_orders:
                    user_orders[order_id]['status'] = new_status
                    save_dialogs(dialogs)
                    return True
        
        return False
    
    @staticmethod
    def get_user_orders_count(user_id):
        """Получить количество заказов пользователя"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        count = 0
        
        for date_str, users in dialogs.items():
            if not is_date_format(date_str):
                continue
            
            if user_id in users:
                count += len(users[user_id])
        
        return count
    
    @staticmethod
    def get_order_by_id(order_id):
        """Найти заказ по ID"""
        dialogs = load_dialogs()
        
        for date_str, users in dialogs.items():
            if not is_date_format(date_str):
                continue
            
            for user_id, user_orders in users.items():
                if order_id in user_orders:
                    return {
                        'date': date_str,
                        'user_id': int(user_id),
                        'order_id': order_id,
                        **user_orders[order_id]
                    }
        return None

    @staticmethod
    def get_user_orders(user_id):
        """Получить все заказы пользователя"""
        user_id = str(user_id)
        dialogs = load_dialogs()
        orders = []
        
        for date_str, users in dialogs.items():
            if not is_date_format(date_str):
                continue
            
            if user_id in users:
                for order_id, order_data in users[user_id].items():
                    orders.append({
                        'date': date_str,
                        'user_id': int(user_id),
                        'order_id': order_id,
                        **order_data
                    })
        
        # Сортировка по дате (новые сначала)
        orders.sort(key=lambda x: datetime.strptime(x['date'], "%d.%m.%Y"), reverse=True)
        return orders
    # Метод для получения статистики
    
    @staticmethod
    def get_daily_stats(date_str=None):
        """Получить статистику за день"""
        if date_str is None:
            date_str = datetime.now().strftime("%d.%m.%Y")
        
        dialogs = load_dialogs()
        
        if date_str not in dialogs:
            return {
                'total_orders': 0,
                'total_revenue': 0,
                'active_orders': 0,
                'completed_orders': 0
            }
        
        daily_orders = dialogs[date_str]
        total_orders = 0
        total_revenue = 0
        active_orders = 0
        completed_orders = 0
        
        for user_orders in daily_orders.values():
            total_orders += len(user_orders)
            for order_data in user_orders.values():
                total_revenue += order_data.get('final_total', 0)
                if order_data.get('status') == 'активный':
                    active_orders += 1
                elif order_data.get('status') == 'завершен':
                    completed_orders += 1
        
        return {
            'total_orders': total_orders,
            'total_revenue': total_revenue,
            'active_orders': active_orders,
            'completed_orders': completed_orders
        }













def is_date_format(date_str):
    """Проверить, является ли строка датой формата ДД.ММ.ГГГГ"""
    try:
        datetime.strptime(date_str, "%d.%m.%Y")
        return True
    except (ValueError, TypeError):
        return False

# ============ УВЕДОМЛЕНИЯ (report.json) ============

def add_report_request(user_id, product_name, phone, name):
    """Добавить запрос на уведомление"""
    try:
        with open(REPORT_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = []

    data.append({
        'id': user_id,
        'product': product_name,
        'phone': phone,
        'name': name,
        'date': datetime.now().strftime("%d.%m.%y")
    })

    with open(REPORT_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ============ РАБОТА С FISH.DB (ТОВАРЫ) ============

def get_product_from_db(product_name):
    """Получить товар из базы"""
    try:
        conn = sqlite3.connect(FISH_DB)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT p.id, p.name, p.price_per_kg, p.stock, p.attribute, c.name as category
            FROM products p
            JOIN categories c ON p.category_id = c.id
            WHERE p.name = ?
        """, (product_name,))
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'id': result[0],
                'name': result[1],
                'price': result[2],
                'stock': bool(result[3]),
                'attribute': result[4],
                'category': result[5]
            }
        return None
    except Exception as e:
        print(f"[ERROR] get_product_from_db: {e}")
        return None

def get_products_from_db_by_category(category_id):
    """Получить все товары в категории из базы"""
    try:
        conn = sqlite3.connect(FISH_DB)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, price_per_kg, stock, attribute
            FROM products
            WHERE category_id = ?
            ORDER BY name
        """, (category_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        products = []
        for result in results:
            products.append({
                'id': result[0],
                'name': result[1],
                'price': result[2],
                'stock': bool(result[3]),
                'attribute': result[4]
            })
        
        return products
    except Exception as e:
        print(f"[ERROR] get_products_from_db_by_category: {e}")
        return []

def get_all_categories_from_db():
    """Получить все категории из базы"""
    try:
        conn = sqlite3.connect(FISH_DB)
        cursor = conn.cursor()
        
        cursor.execute("SELECT id, name FROM categories ORDER BY id")
        results = cursor.fetchall()
        conn.close()
        
        return [(r[0], r[1]) for r in results]
    except Exception as e:
        print(f"[ERROR] get_all_categories_from_db: {e}")
        return []

def update_product_stock_in_db(product_name, stock, attribute=None):
    """Обновить наличие товара в базе"""
    try:
        conn = sqlite3.connect(FISH_DB)
        cursor = conn.cursor()
        
        stock_int = 1 if stock else 0
        attribute_int = 1 if attribute is True else (0 if attribute is False else None)
        
        cursor.execute("""
            UPDATE products
            SET stock = ?, attribute = ?
            WHERE name = ?
        """, (stock_int, attribute_int, product_name))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"[ERROR] update_product_stock_in_db: {e}")
        return False
    
    # Добавить эти функции в конец db.py


def get_all_products_from_db():
    """Получить все товары из БД"""
    try:
        conn = sqlite3.connect(FISH_DB)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, name, category_id, price_per_kg, stock, attribute
            FROM products
            ORDER BY category_id, name
        """)
        
        results = cursor.fetchall()
        conn.close()
        
        products = []
        for result in results:
            products.append({
                'id': result[0],
                'name': result[1],
                'category_id': result[2],
                'price': result[3],
                'stock': bool(result[4]),
                'attribute': result[5]
            })
        
        return products
    except Exception as e:
        print(f"[ERROR] get_all_products_from_db: {e}")
        return []