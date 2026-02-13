"""
Клавиатуры для бота
Основное меню - ReplyMarkup
Остальные меню - InlineMarkup
"""

from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from app.db import get_all_categories_from_db, get_products_from_db_by_category
from app.products import get_icon
import app.products as products

# ============ ОСНОВНОЕ МЕНЮ (ReplyMarkup) ============

def main_user_menu():
    """Основное меню пользователя"""
    markup = ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(
        KeyboardButton('Позвонить 📞'),
        KeyboardButton('ЗАКАЗАТЬ 🛒'),
        KeyboardButton('Вопросы ❓'),
        KeyboardButton('Контакты 📝')
    )
    return markup

def main_admin_menu():
    """Основное меню администратора"""
    markup = ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    markup.add(
        KeyboardButton('Позвонить 📞'),
        KeyboardButton('ЗАКАЗАТЬ 🛒'),
        KeyboardButton('Вопросы ❓'),
        KeyboardButton('ЗАКАЗЫ'),
        KeyboardButton('Список пользователей 👨‍👨‍👧'),
        KeyboardButton('Обновить товары 🔄'),
        KeyboardButton('Редактировать товары 🛍️')  # Новая кнопка
    )
    return markup

# ============ INLINE МЕНЮ ============

def back_button(callback_data='back_to_main'):
    """Кнопка назад"""
    markup = InlineKeyboardMarkup()
    markup.add(InlineKeyboardButton('Назад🔙', callback_data=callback_data))
    return markup

def categories_menu():
    """Меню выбора категории товаров"""
    markup = InlineKeyboardMarkup(row_width=2)
    
    categories = get_all_categories_from_db()
    
    for cat_id, cat_name in categories:
        markup.add(InlineKeyboardButton(cat_name, callback_data=f'category_{cat_id}'))
    
    markup.add(
        InlineKeyboardButton('Назад🔙', callback_data='back_to_main'),
        InlineKeyboardButton('Корзина🛒', callback_data='show_cart')
    )
    return markup

def products_menu(category_id):
    """Меню продуктов в категории"""
    markup = InlineKeyboardMarkup(row_width=2)
    
    products = get_products_from_db_by_category(category_id)
    
    for product in products:
        name = product['name']
        price = product['price']
        stock = product['stock']
        attribute = product['attribute']
        
        icon = get_icon(stock, attribute)
        button_text = f"{name} {icon}\n{price:.0f} руб/кг"
        
        markup.add(InlineKeyboardButton(button_text, callback_data=f'product_{product["id"]}'))
    
    markup.add(
        InlineKeyboardButton('Назад🔙', callback_data='back_to_categories'),
        InlineKeyboardButton('Корзина🛒', callback_data='show_cart')
    )
    return markup

def questions_menu():
    """Меню вопросов"""
    from app.text import questions
    markup = InlineKeyboardMarkup(row_width=1)
    
    for i, question in enumerate(questions):
        markup.add(InlineKeyboardButton(question, callback_data=f'q_{i}'))
    
    markup.add(InlineKeyboardButton('Назад🔙', callback_data='back_to_main'))
    return markup

def cart_menu():
    """Меню корзины"""
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton('Оформить заказ✅', callback_data='checkout'),
        InlineKeyboardButton('Очистить корзину❌', callback_data='clear_cart'),
        InlineKeyboardButton('Назад🔙', callback_data='back_to_categories')
    )
    return markup

def order_type_menu():
    """Меню выбора типа заказа (для товаров в наличии)"""
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton('Купить сегодня🌝☀', callback_data='order_today'),
        InlineKeyboardButton('Заказать на дату✔📋', callback_data='order_scheduled'),
        InlineKeyboardButton('Назад🔙', callback_data='back_to_cart')
    )
    return markup

def delivery_menu():
    """Меню доставки"""
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton('Доставка 🚛', callback_data='delivery'),
        InlineKeyboardButton('Самовывоз 🚘', callback_data='pickup'),
        InlineKeyboardButton('Назад🔙', callback_data='back_to_order_type')
    )
    return markup

def yes_no_inline_menu():
    """Inline меню Да/Нет"""
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("✅ Да", callback_data="yes"),
        InlineKeyboardButton("❌ Нет", callback_data="no")
    )
    return markup

def notification_menu(product_name):
    """Меню уведомления о товаре"""
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton('Сообщить о поступлении❌📢💬', callback_data=f'notify_{product_name}'),
        InlineKeyboardButton('Назад🔙', callback_data='back_to_categories')
    )
    return markup

def order_when_out_of_stock_menu():
    """Меню когда товар можно заказать (товар под заказ)"""
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton('Заказать✔📋', callback_data='order_scheduled'),
        InlineKeyboardButton('Назад🔙', callback_data='back_to_categories')
    )
    return markup

def admin_orders_menu():
    """Меню статусов заказов для админа"""
    markup = InlineKeyboardMarkup(row_width=1)
    markup.add(
        InlineKeyboardButton('Активные', callback_data='orders_active'),
        InlineKeyboardButton('Выполненные', callback_data='orders_completed'),
        InlineKeyboardButton('Отмененные', callback_data='orders_cancelled'),
        InlineKeyboardButton('Назад🔙', callback_data='back_to_main')
    )
    return markup

def order_action_buttons(order_id):
    """Кнопки действия с заказом"""
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton('Выполнено✅👍', callback_data=f'complete_{order_id}'),
        InlineKeyboardButton('Отменить❎🙅', callback_data=f'cancel_{order_id}')
    )
    return markup

# def back_to_admin_menu_button():
#     """Кнопка назад в меню админа"""
#     markup = InlineKeyboardMarkup()
#     markup.add(InlineKeyboardButton('Назад🔙', callback_data='back_to_admin_menu'))
#     return markup

def quantity_input_keyboard():
    """Клавиатура для ввода количества"""
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(KeyboardButton('Назад🔙'))
    return markup

def input_keyboard():
    """Клавиатура для ввода данных (телефон, имя, адрес)"""
    markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    markup.add(KeyboardButton('Отменить❌'))
    return markup





CATEGORY_NAMES = {
    1: "🐟 Рыба горячего копчения (г/к)",
    2: "🎣 Рыба холодного копчения (х/к)", 
    3: "❄️ Рыба охлажденная (охл.)",
    4: "🧊 Рыба свежемороженая (св/м)",
    5: "🌞 Рыба вяленая (вял)",
    6: "📦 Другое"
}

# Клавиатура для выбора категории при редактировании
def edit_categories_keyboard():
    keyboard = InlineKeyboardMarkup()
    for cat_id, cat_name in CATEGORY_NAMES.items():
        keyboard.add(InlineKeyboardButton(
            cat_name, 
            callback_data=f"edit_cat_{cat_id}"
        ))
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="admin_menu"))
    return keyboard

# Клавиатура с товарами выбранной категории
def edit_products_keyboard(category_id):
    keyboard = InlineKeyboardMarkup()
    
    for product_name, product_data in products.PRODUCTS.items():
        if product_data.get('category') == category_id:
            price = product_data['price']
            stock = "✅" if product_data['stock'] else "❌"
            
            # Определяем текст атрибута
            attribute = product_data['attribute']
            if attribute is None:
                attr_text = "обычный"
            elif attribute is True:
                attr_text = "заказ"
            else:
                attr_text = "уведомление"
            
            keyboard.add(InlineKeyboardButton(
                f"{product_name} - {price} руб/кг {stock} ({attr_text})", 
                callback_data=f"edit_prod_{product_name}"
            ))
    
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data="edit_product_start"))
    return keyboard

# Клавиатура меню редактирования конкретного товара
def edit_product_menu_keyboard(product_name):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("💰 Цена", callback_data=f"edit_price_{product_name}"))
    keyboard.add(InlineKeyboardButton("📦 Наличие", callback_data=f"edit_stock_{product_name}"))
    keyboard.add(InlineKeyboardButton("🏷️ Атрибут", callback_data=f"edit_attribute_{product_name}"))
    
    # Получаем категорию товара для кнопки "Назад"
    category_id = products.PRODUCTS[product_name]['category']
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data=f"edit_cat_{category_id}"))
    return keyboard

# Клавиатура для изменения наличия
def edit_stock_keyboard(product_name):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("✅ В наличии", callback_data=f"set_stock_{product_name}_True"))
    keyboard.add(InlineKeyboardButton("❌ Нет в наличии", callback_data=f"set_stock_{product_name}_False"))
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data=f"edit_prod_{product_name}"))
    return keyboard

# Клавиатура для изменения атрибута
def edit_attribute_keyboard(product_name):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("📋 Заказать", callback_data=f"set_attr_{product_name}_True"))
    keyboard.add(InlineKeyboardButton("🔔 Сообщить о поступлении", callback_data=f"set_attr_{product_name}_False"))
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data=f"edit_prod_{product_name}"))
    return keyboard

# Клавиатура "Назад" к товару
def back_to_product_keyboard(product_name):
    keyboard = InlineKeyboardMarkup()
    keyboard.add(InlineKeyboardButton("◀️ Назад", callback_data=f"edit_prod_{product_name}"))
    return keyboard

#Коментарий к заказу
def comment_inline_menu():
    """Inline меню для вопроса о комментарии к заказу"""
    keyboard = InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        InlineKeyboardButton("✅ Да", callback_data="comment_yes"),
        InlineKeyboardButton("❌ Нет", callback_data="comment_no")
    )
    return keyboard