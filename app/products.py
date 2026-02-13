import re
import os

# Справочник всех товаров с ценами, категориями и наличием
# Структура: товар -> {price, category_id, stock, attribute}
# stock: True - в наличии, False - нет в наличии
# attribute: None - обычный товар, True - можно заказать, False - требуется уведомление

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE_DIR, 'products.py')


PRODUCTS = {
    # Категория 1: Рыба горячего копчения
    "Лещ г/к": {"price": 550, "category": 1, "stock": True, "attribute": None},
    "Налим г/к": {"price": 800, "category": 1, "stock": True, "attribute": None},
    "Пелядь г/к": {"price": 850, "category": 1, "stock": True, "attribute": None},
    "Скумбрия г/к": {"price": 850, "category": 1, "stock": True, "attribute": None},
    "Судак г/к": {"price": 850, "category": 1, "stock": True, "attribute": None},
    "Терпуг г/к": {"price": 950, "category": 1, "stock": True, "attribute": None},
    "Щука г/к": {"price": 550, "category": 1, "stock": True, "attribute": None},
    "Карп г/к": {"price": 650, "category": 1, "stock": True, "attribute": None},
    "Горбуша г/к": {"price": 950, "category": 1, "stock": True, "attribute": None},
    "Морской окунь г/к": {"price": 1000, "category": 1, "stock": True, "attribute": None},

    # Категория 2: Рыба холодного копчения
    "Горбуша х/к": {"price": 900, "category": 2, "stock": True, "attribute": None},
    "Камбала х/к": {"price": 950, "category": 2, "stock": False, "attribute": True},
    "Пелядь х/к": {"price": 850, "category": 2, "stock": False, "attribute": True},
    "Скумбрия х/к": {"price": 700, "category": 2, "stock": True, "attribute": None},
    "Судак х/к": {"price": 850, "category": 2, "stock": False, "attribute": True},
    "Щука х/к": {"price": 600, "category": 2, "stock": True, "attribute": None},

    # Категория 3: Охлажденная рыба
    "Карась охл.": {"price": 150, "category": 3, "stock": True, "attribute": None},
    "Карп охл.": {"price": 430, "category": 3, "stock": True, "attribute": None},
    "Лещ охл.": {"price": 300, "category": 3, "stock": True, "attribute": None},
    "Налим охл.": {"price": 450, "category": 3, "stock": True, "attribute": None},
    "Судак охл.": {"price": 480, "category": 3, "stock": True, "attribute": None},
    "Щука охл.": {"price": 400, "category": 3, "stock": True, "attribute": None},
    "Чебак охл.": {"price": 150, "category": 3, "stock": False, "attribute": False},

    # Категория 4: Св/мороженая рыба
    "Дорадо св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Зубатка св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Кефаль св/м": {"price": 600, "category": 4, "stock": True, "attribute": None},
    "Кета св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Кижуч св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Камбала св/м": {"price": 450, "category": 4, "stock": True, "attribute": None},
    "Карась св/м": {"price": 120, "category": 4, "stock": True, "attribute": None},
    "Карп св/м": {"price": 450, "category": 4, "stock": True, "attribute": None},
    "Корюшка св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Лакедра св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Лещ св/м": {"price": 300, "category": 4, "stock": True, "attribute": None},
    "Лосось св/м": {"price": 1450, "category": 4, "stock": True, "attribute": None},
    "Минтай св/м": {"price": 560, "category": 4, "stock": True, "attribute": None},
    "Морской окунь св/м": {"price": 650, "category": 4, "stock": True, "attribute": None},
    "Навага св/м": {"price": 1000, "category": 4, "stock": True, "attribute": None},
    "Сельдь св/м": {"price": 450, "category": 4, "stock": True, "attribute": None},
    "Сибас св/м": {"price": 1000, "category": 4, "stock": False, "attribute": True},
    "Скумбрия св/м": {"price": 550, "category": 4, "stock": True, "attribute": None},
    "Судак св/м": {"price": 450, "category": 4, "stock": True, "attribute": None},
    "Терпуг св/м": {"price": 650, "category": 4, "stock": True, "attribute": None},
    "Форель св/м": {"price": 1250, "category": 4, "stock": False, "attribute": True},
    "Чебак св/м": {"price": 120, "category": 4, "stock": False, "attribute": False},
    "Щука св/м": {"price": 400, "category": 4, "stock": True, "attribute": None},

    # Категория 5: Вяленая рыба
    "Лещ вял": {"price": 300, "category": 5, "stock": True, "attribute": None},
    "Окунь вял": {"price": 500, "category": 5, "stock": False, "attribute": False},
    "Судак вял": {"price": 1100, "category": 5, "stock": False, "attribute": True},
    "Щука вял": {"price": 1000, "category": 5, "stock": True, "attribute": None},
    "Чебак вял": {"price": 500, "category": 5, "stock": True, "attribute": None},

    # Категория 6: Другое
    "Икра леща": {"price": 300, "category": 6, "stock": True, "attribute": None},
    "Икра семги": {"price": 600, "category": 6, "stock": True, "attribute": None},
    "Икра щуки": {"price": 450, "category": 6, "stock": True, "attribute": None},
    "Котлеты рыбные": {"price": 500, "category": 6, "stock": True, "attribute": None},
    "Креветка 250": {"price": 650, "category": 6, "stock": True, "attribute": None},
    "Креветка 70/90": {"price": 700, "category": 6, "stock": True, "attribute": None},
    "Мясо мидии": {"price": 600, "category": 6, "stock": True, "attribute": None},
    "Отходы рыбные": {"price": 10, "category": 6, "stock": True, "attribute": None},
    "Пельмени лещ": {"price": 600, "category": 6, "stock": True, "attribute": None},
    "Пельмени щука": {"price": 600, "category": 6, "stock": True, "attribute": None},
    "Филе горбуши": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе кальмара": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе кеты": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе леща": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе масляной": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе минтая": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе окуня": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе палтуса": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе судака": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Филе тилапии": {"price": 600, "category": 6, "stock": True, "attribute": None},
    "Филе щуки": {"price": 800, "category": 6, "stock": True, "attribute": None},
    "Фарш леща": {"price": 500, "category": 6, "stock": True, "attribute": None},
    "Фарш щуки": {"price": 600, "category": 6, "stock": True, "attribute": None},
    "Щепа ольховая": {"price": 100, "category": 6, "stock": True, "attribute": None},
}

# Категории
CATEGORIES = {
    1: "🐟 Рыба горячего копчения (г/к)",
    2: "🎣 Рыба холодного копчения (х/к)", 
    3: "❄️ Рыба охлажденная (охл.)",
    4: "🧊 Рыба свежемороженая (св/м)",
    5: "🌞 Рыба вяленая (вял)",
    6: "📦 Другое"
}


def get_product(product_name):
    """Получить товар по названию"""
    return PRODUCTS.get(product_name)

def get_products_by_category(category_id):
    """Получить все товары в категории"""
    products = {}
    for name, data in PRODUCTS.items():
        if data['category'] == category_id:
            products[name] = data
    return products

def get_all_categories():
    """Получить все категории"""
    return CATEGORIES

# Функция для получения названия категории по ID
def get_category_name(category_id):
    return CATEGORIES.get(category_id, f"Категория {category_id}")

def get_icon(stock, attribute):
    """Получить иконку для товара"""
    if stock:
        return "☑"
    elif attribute is True:  # Можно заказать
        return "✔📋"
    elif attribute is False:  # Требуется уведомление
        return "❌📢"
    return ""

# Функция обновления цены товара в файле
def update_product_price(product_name, new_price):
    with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Более точный паттерн: ищем именно поле price для конкретного товара
    pattern = rf'("{re.escape(product_name)}":\s*\{{[^}}]*?"price":\s*)(\d+)'
    
    def replacement(match):
        return match.group(1) + str(new_price)
    
    content = re.sub(pattern, replacement, content)
    
    with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Обновляем в памяти
    if product_name in PRODUCTS:
        PRODUCTS[product_name]['price'] = new_price

# Функция обновления наличия товара в файле
def update_product_stock(product_name, in_stock):
    with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Обновляем stock
    pattern_stock = rf'("{re.escape(product_name)}":\s*\{{[^}}]*?"stock":\s*)(True|False)'
    content = re.sub(pattern_stock, rf'\1{in_stock}', content)
    
    # Обновляем attribute
    if in_stock:
        new_attribute = 'None'
    else:
        new_attribute = 'True'
    
    pattern_attribute = rf'("{re.escape(product_name)}":\s*\{{[^}}]*?"attribute":\s*)(True|False|None)'
    content = re.sub(pattern_attribute, rf'\1{new_attribute}', content)
    
    with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Обновляем в памяти
    if product_name in PRODUCTS:
        PRODUCTS[product_name]['stock'] = in_stock
        PRODUCTS[product_name]['attribute'] = None if in_stock else True

# Функция обновления атрибута товара в файле
def update_product_attribute(product_name, new_attribute):
    with open(PRODUCTS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()
    
    pattern = rf'("{product_name}":\s*\{{[^}}]*"attribute":\s*)(True|False|None)'
    content = re.sub(pattern, rf'\1{new_attribute}', content)
    
    with open(PRODUCTS_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Обновляем в памяти
    PRODUCTS[product_name]['attribute'] = new_attribute

