import re
import app.products as products
from datetime import datetime
from app.db import (
    add_user, get_user, update_user_phone, update_user_name,
    update_user_address, load_users, add_report_request,
    UserState, Cart, Order)
from app.text import (
    questions, answers_to_questions, messages, hi_message, hi_youself,
    user_menu_buttons, admin_menu_buttons)
from app.keyboards import (
    main_user_menu, main_admin_menu, categories_menu, products_menu,
    questions_menu, cart_menu, order_type_menu, delivery_menu,
    yes_no_inline_menu, notification_menu, admin_orders_menu, order_action_buttons,
    back_button, input_keyboard, comment_inline_menu, edit_product_menu_keyboard, back_to_product_keyboard,edit_stock_keyboard,
    edit_categories_keyboard,edit_products_keyboard, edit_attribute_keyboard )
from app.products import get_product
import logging
from app.daily_raport import send_daily_raport
from config import ADMIN_ID, PHONE



logger = logging.getLogger(__name__)


def handle_address_confirmation(call, bot):
    """Обработка подтверждения адреса доставки"""
    user_id = call.from_user.id
    data = call.data
    
    if data == 'yes':
        # Подтверждение адреса
        user = get_user(user_id)
        user_address = user.get('address', 'не указан')
        
        bot.edit_message_text(
            chat_id=user_id,
            message_id=call.message.message_id,
            text=f"✅ Адрес подтверждён: {user_address}"
        )
        
        handle_address_selection(user_id, user_address, bot)        
        
    elif data == 'no':
        # Запрос нового адреса
        bot.edit_message_text(
            chat_id=user_id,
            message_id=call.message.message_id,
            text="🏠 Укажите новый адрес доставки:"
        )
        UserState.set_state(user_id, 'awaiting_address')


# Вместо прямого вызова finalize_order после выбора адреса:
def handle_address_selection(user_id, address, bot):
    """Обработка выбора адреса с запросом комментария"""
    UserState.set_temp_data(user_id, 'selected_address', address)
    
    # Запрашиваем комментарий
    bot.send_message(
        user_id,
        "💬 Хотите добавить комментарий к заказу?",
        reply_markup=comment_inline_menu()
    )



def register_handlers(bot):
    """Регистрация всех обработчиков"""

    # ============ КОМАНДА START ============
    @bot.message_handler(commands=['start'])
    def start(message):
        user_id = message.from_user.id
        first_name = message.from_user.first_name or 'Пользователь'
        
        add_user(user_id, first_name)

        if user_id == ADMIN_ID:
            text = f"{hi_message}, администратор! {hi_youself}"
            markup = main_admin_menu()
        else:
            text = f"{hi_message}, {first_name}! {hi_youself}"
            markup = main_user_menu()

        bot.send_message(user_id, text, reply_markup=markup)

       # ============ КОМАНДА raport ============
    @bot.message_handler(commands=['raport'])
    def handle_raport(message):
        if message.chat.id != ADMIN_ID:
            bot.reply_to(message, "❌ У вас нет прав на эту команду.")
            return

        logger.info(f"👤 Админ {message.from_user.username} ({message.chat.id}) запросил отчёт вручную.")
        bot.reply_to(message, "🔄 Генерирую отчёт...")
        try:
            send_daily_raport(bot)
        except Exception as e:
            bot.send_message(ADMIN_ID, f"⚠️ Ошибка при генерации отчёта: {str(e)}")
            logger.error(f"Ошибка при /raport от {message.from_user.id}: {e}")

    
    # ============ CALLBACK ЗАПРОСЫ ============
    @bot.callback_query_handler(func=lambda call: True)
    def callback_handler(call):
        
        user_id = call.from_user.id
        data = call.data
              # === ОБРАБОТКА КОММЕНТАРИЕВ ===
        if data.startswith('comment_'):
            temp_data = UserState.get_temp_data(user_id) or {}
            
            if data == 'comment_no':
                UserState.set_temp_data(user_id, 'order_comment', '')
                temp_data = UserState.get_temp_data(user_id) or {}
                # Нет комментария - сразу финализируем
                address = temp_data.get('selected_address')
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text="✅ Комментарий не добавлен"
                )
                finalize_order(user_id, address, bot)
                
            elif data == 'comment_yes':
                # Да - запрашиваем текст комментария
                UserState.set_state(call.message.chat.id, 'waiting_for_comment')
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text="📝 Напишите ваш комментарий к заказу:",reply_markup=None
                )
                
            
            bot.answer_callback_query(call.id)
            return  # Важно: завершаем обработку здесь 

        bot.answer_callback_query(call.id)   
        # === НАЗАД В ГЛАВНОЕ МЕНЮ ===
        if data == 'back_to_main':
            if user_id == ADMIN_ID:
                markup = main_admin_menu()
            else:
                markup = main_user_menu()
            
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text="Главное меню:",
                    reply_markup=None
                )
            except:
                pass
            
            bot.send_message(user_id, "Главное меню:", reply_markup=markup)

        # === КАТЕГОРИИ ===
        elif data.startswith('category_'):
            category_id = int(data.split('_')[1])
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text='Выберите товар:',
                    reply_markup=products_menu(category_id)
                )
            except:
                bot.send_message(user_id, 'Выберите товар:', 
                               reply_markup=products_menu(category_id))
                

        # === ТОВАРЫ ===
        elif data.startswith('product_'):
            product_id = int(data.split('_')[1])
            handle_product_selection(call, product_id, bot)

        # === ВОПРОСЫ ===
        elif data.startswith('q_'):
            q_index = int(data.split('_')[1])
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text=f'<b>{questions[q_index]}</b>\n\n{answers_to_questions[q_index]}',
                    parse_mode='HTML',
                    reply_markup=back_button('back_to_main')
                )
            except:
                bot.send_message(user_id,
                    f'<b>{questions[q_index]}</b>\n\n{answers_to_questions[q_index]}',
                    parse_mode='HTML',
                    reply_markup=back_button('back_to_main'))

        # === КОРЗИНА ===
        elif data == 'show_cart':
            show_cart(call, bot)

        elif data == 'back_to_categories':
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text='Выберите категорию:',
                    reply_markup=categories_menu()
                )
            except:
                bot.send_message(user_id, 'Выберите категорию:', 
                               reply_markup=categories_menu())

        elif data == 'clear_cart':
            Cart.clear_cart(user_id)
            bot.send_message(user_id, 'Корзина очищена.')

        # === ОФОРМЛЕНИЕ ЗАКАЗА ===
        elif data == 'checkout':
            handle_checkout(call, bot)

        # === ТИП ЗАКАЗА ===
        elif data == 'order_today':
            UserState.set_temp_data(user_id, 'order_type', 'today')
            UserState.set_state(user_id, 'awaiting_order_time')
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text='⏰Укажите время, к которому приготовить заказ (например: 18:00):',
                    reply_markup=back_button('back_to_cart')
                )
            except:
                bot.send_message(user_id,
                    '⏰Укажите время, к которому приготовить заказ (например: 18:00):',
                    reply_markup=back_button('back_to_cart'))

        elif data == 'order_scheduled':
            UserState.set_temp_data(user_id, 'order_type', 'scheduled')
            UserState.set_state(user_id, 'awaiting_order_date')
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text='📅Укажите дату (ДД.ММ.ГГ):',
                    reply_markup=back_button('back_to_cart')
                )
            except:
                bot.send_message(user_id,
                    '📅Укажите дату (ДД.ММ.ГГ):',
                    reply_markup=back_button('back_to_cart'))

        # === ДОСТАВКА ===
        elif data == 'delivery':
            handle_delivery_address(call, bot, user_id)

        elif data == 'pickup':
              # Для самовывоза тоже запрашиваем комментарий
            handle_address_selection(user_id, 'Самовывоз', bot)
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text='✅ Самовывоз выбран.'
                )
            except:
                pass

        elif data == 'back_to_cart':
            show_cart(call, bot)

        elif data == 'back_to_order_type':
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text='Выберите тип заказа:',
                    reply_markup=order_type_menu()
                )
            except:
                bot.send_message(user_id, 'Выберите тип заказа:', 
                               reply_markup=order_type_menu())
        elif data in ['yes', 'no']:
            handle_address_confirmation(call,bot)

        # === УВЕДОМЛЕНИЯ ===
        elif data.startswith('notify_'):
            product_name = data.split('_', 1)[1]
            handle_notification_request(call, product_name, bot)

        # === АДМИН: ЗАКАЗЫ ===
        elif data == 'orders_active':
            show_orders_by_status(bot, user_id, 'активный')

        elif data == 'orders_completed':
            show_orders_by_status(bot, user_id, 'выполненый')

        elif data == 'orders_cancelled':
            show_orders_by_status(bot, user_id, 'отмененный')

        # === АДМИН: ДЕЙСТВИЯ С ЗАКАЗОМ ===
        elif data.startswith('complete_'):
            order_id = data.split('_', 1)[1]
            Order.update_order_status(order_id, 'выполненый')
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text=call.message.text + f'\n\n{messages["completed"]}',
                    reply_markup=None
                )
            except:
                pass

        elif data.startswith('cancel_'):
            order_id = data.split('_', 1)[1]
            Order.update_order_status(order_id, 'отмененный')
            try:
                bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text=call.message.text + f'\n\n{messages["cancelled"]}',
                    reply_markup=None
                )
            except:
                pass

        elif data == 'back_to_main':
            if user_id == ADMIN_ID:
                bot.send_message(user_id, "Главное меню:", reply_markup=main_admin_menu())
        # === РЕДАКТИРОВАНИЕ ТОВАРОВ (НОВЫЕ ОБРАБОТЧИКИ) ===
    
        # Начало редактирования товаров
        elif data == "edit_product_start":
            if user_id == ADMIN_ID:
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text="📁 Выберите категорию для редактирования:",
                        reply_markup=edit_categories_keyboard()
                    )
                except:
                    bot.send_message(user_id, "📁 Выберите категорию для редактирования:",
                                reply_markup=edit_categories_keyboard())

        # Выбор категории для редактирования
        elif data.startswith("edit_cat_"):
            if user_id == ADMIN_ID:
                category_id = int(data.replace("edit_cat_", ""))
                category_name = products.get_category_name(category_id)
                
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=f"📦 Товары категории '{category_name}':",
                        reply_markup=edit_products_keyboard(category_id)
                    )
                except:
                    bot.send_message(user_id, f"📦 Товары категории '{category_name}':",
                                reply_markup=edit_products_keyboard(category_id))

        # Выбор товара для редактирования
        elif data.startswith("edit_prod_"):
            if user_id == ADMIN_ID:
                product_name = data.replace("edit_prod_", "")
                
                if product_name in products.PRODUCTS:
                    product_data = products.PRODUCTS[product_name]
                    price = product_data['price']
                    stock_text = "В наличии" if product_data['stock'] else "Нет в наличии"
                    category_name = products.get_category_name(product_data['category'])
                    
                    # Определяем текст для атрибута
                    attribute_text = "обычный товар"
                    if product_data['attribute'] is True:
                        attribute_text = "можно заказать"
                    elif product_data['attribute'] is False:
                        attribute_text = "требуется уведомление"
                    
                    try:
                        bot.edit_message_text(
                            chat_id=call.message.chat.id,
                            message_id=call.message.message_id,
                            text=f"🛒 Редактирование товара:\n\n"
                                f"📝 Название: {product_name}\n"
                                f"📂 Категория: {category_name}\n"
                                f"💰 Цена: {price} руб/кг\n"
                                f"📦 Наличие: {stock_text}\n"
                                f"🏷️ Атрибут: {attribute_text}",
                            reply_markup= edit_product_menu_keyboard(product_name)
                        )
                    except:
                        bot.send_message(user_id,
                            f"🛒 Редактирование товара:\n\n"
                            f"📝 Название: {product_name}\n"
                            f"📂 Категория: {category_name}\n"
                            f"💰 Цена: {price} руб/кг\n"
                            f"📦 Наличие: {stock_text}\n"
                            f"🏷️ Атрибут: {attribute_text}",
                            reply_markup= edit_product_menu_keyboard(product_name))

        # Редактирование цены
        elif data.startswith("edit_price_"):
             if user_id == ADMIN_ID:
                product_name = data.replace("edit_price_", "")
                
                # Сохраняем данные для следующего шага с помощью UserState
                UserState.set_state(user_id, 'waiting_price_input')
                UserState.set_temp_data(user_id, 'editing_product', product_name)
                
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=f"💰 Введите новую цену для \"{product_name}\" в рублях (только целые положительные числа):",
                        reply_markup=back_to_product_keyboard(product_name)
                    )
                except:
                    bot.send_message(user_id,
                        f"💰 Введите новую цену для \"{product_name}\" в рублях (только целые положительные числа):",
                        reply_markup=back_to_product_keyboard(product_name))

        # Редактирование наличия
        elif data.startswith("edit_stock_"):
            if user_id == ADMIN_ID:
                product_name = data.replace("edit_stock_", "")
                
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=f"📦 Изменение наличия для \"{product_name}\":",
                        reply_markup=edit_stock_keyboard(product_name)
                    )
                except:
                    bot.send_message(user_id,
                        f"📦 Изменение наличия для \"{product_name}\":",
                        reply_markup=edit_stock_keyboard(product_name))

        # Установка наличия
        elif data.startswith("set_stock_"):
            if user_id == ADMIN_ID:
                data_parts = data.split('_')
                product_name = data_parts[2]
                new_stock = data_parts[3] == 'True'
                
                # Обновляем наличие в файле
                products.update_product_stock(product_name, new_stock)
                
                stock_text = "В наличии" if new_stock else "Нет в наличии"
                
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=f"✅ Наличие товара изменено на: \"{stock_text}\"",
                        reply_markup=back_to_product_keyboard(product_name)
                    )
                except:
                    bot.send_message(user_id,
                        f"✅ Наличие товара изменено на: \"{stock_text}\"",
                        reply_markup=back_to_product_keyboard(product_name))

        # Редактирование атрибута
        elif data.startswith("edit_attribute_"):
            if user_id == ADMIN_ID:
                product_name = data.replace("edit_attribute_", "")
                product_data = products.PRODUCTS[product_name]
                
                if product_data['stock']:
                    # Товар в наличии - атрибут всегда None
                    try:
                        bot.edit_message_text(
                            chat_id=call.message.chat.id,
                            message_id=call.message.message_id,
                            text=f"ℹ️ У товаров \"В наличии\" нет атрибутов",
                            reply_markup=back_to_product_keyboard(product_name)
                        )
                    except:
                        bot.send_message(user_id,
                            f"ℹ️ У товаров \"В наличии\" нет атрибутов",
                            reply_markup=back_to_product_keyboard(product_name))
                    return
                
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=f"🏷️ Изменение атрибута для \"{product_name}\":",
                        reply_markup=edit_attribute_keyboard(product_name)
                    )
                except:
                    bot.send_message(user_id,
                        f"🏷️ Изменение атрибута для \"{product_name}\":",
                        reply_markup=edit_attribute_keyboard(product_name))

        # Установка атрибута
        elif data.startswith("set_attr_"):
            if user_id == ADMIN_ID:
                data_parts = data.split('_')
                product_name = data_parts[2]
                new_attribute = data_parts[3] == 'True'
                
                # Обновляем атрибут в файле
                products.update_product_attribute(product_name, new_attribute)
                
                attr_text = "Заказать" if new_attribute else "Сообщить о поступлении"
                
                try:
                    bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=f"✅ Атрибут изменен на \"{attr_text}\"",
                        reply_markup=back_to_product_keyboard(product_name)
                    )
                except:
                    bot.send_message(user_id,
                        f"✅ Атрибут изменен на \"{attr_text}\"",
                        reply_markup=back_to_product_keyboard(product_name))        
      
        
        bot.answer_callback_query(call.id)
                        
            
            
            

    # ============ ОБРАБОТЧИК ТЕКСТОВЫХ СООБЩЕНИЙ (Основное меню) ============
    @bot.message_handler(func=lambda message: message.text in user_menu_buttons or message.text in admin_menu_buttons)
    def main_menu_handler(message):
        user_id = message.from_user.id
        text = message.text
        print(f"Получено сообщение: '{text}' от пользователя {user_id}")

        if text == 'Позвонить 📞':
            bot.send_message(user_id, f'Позвонить можно по тел: {PHONE}')

        elif text == 'ЗАКАЗАТЬ 🛒':
            UserState.clear_temp_data(user_id)
            Cart.clear_cart(user_id)
            bot.send_message(user_id, 'Выберите категорию:', reply_markup=categories_menu())

        elif text == 'Вопросы ❓':
            bot.send_message(user_id, 'Часто задаваемые вопросы:', reply_markup=questions_menu())

        elif text == 'Контакты':
            bot.send_message(user_id, f'Павильон в г.Касли, ул.Ленина 10/1\nВремя работы: 09:00 - 20:00\nТел: {PHONE} ')

        elif text == 'ЗАКАЗЫ':
            if user_id == ADMIN_ID:
                bot.send_message(user_id, 'Выберите статус:', reply_markup=admin_orders_menu())

        elif text == 'Список пользователей 👨‍👨‍👧':           
            if user_id == ADMIN_ID:               
                show_users_list(bot, user_id)
                
        elif text == 'Обновить товары 🔄':
            if user_id == ADMIN_ID:
                try:
                    bot.send_message(user_id, '⏳ Обновляю товары...', reply_markup=main_admin_menu())
                    
                    # Импортируем и выполняем синхронизацию
                    from app.init_fish_db import sync_products_from_file
                    result = sync_products_from_file()
                    
                    bot.send_message(user_id, '✅ Товары успешно обновлены!', reply_markup=main_admin_menu())
                    
                except Exception as e:
                    print(f"Ошибка при обновлении товаров: {e}")
                    bot.send_message(user_id, f'❌ Ошибка при обновлении: {str(e)}', reply_markup=main_admin_menu())
            else:
                bot.send_message(user_id, '❌ У вас нет доступа к этой функции')
        


    # ============ ОБРАБОТЧИК ТЕКСТОВЫХ СООБЩЕНИЙ (Состояния) ============
    @bot.message_handler(func=lambda message: UserState.get_state(message.from_user.id) is not None)
    def state_handler(message):
        user_id = message.from_user.id
        state = UserState.get_state(user_id)
        text = message.text.strip()


            # === ОБРАБОТКА КОММЕНТАРИЯ ===
        if state == 'waiting_for_comment':
            UserState.set_temp_data(user_id, 'order_comment', text)
            temp_data = UserState.get_temp_data(user_id) or {}
           # temp_data['order_comment'] = text
            
            
            # Финализируем заказ
            address = temp_data.get('selected_address')
            finalize_order(user_id, address, bot)
            
            # Очищаем состояние
            UserState.set_state(user_id, None)
            return

            # === ОБРАБОТКА ВВОДА ЦЕНЫ (НОВЫЙ БЛОК) ===
        elif state == 'waiting_price_input':
            if user_id == ADMIN_ID:
                user_data = UserState.get_temp_data(user_id)
                product_name = user_data.get('editing_product')
                
                try:
                    new_price = int(text)
                    if new_price <= 0:
                        bot.send_message(user_id, "❌ Цена должна быть положительным числом!")
                        return
                    
                    # Обновляем цену в файле
                    products.update_product_price(product_name, new_price)
                    
                    # Сбрасываем состояние
                    UserState.set_state(user_id, None)
                    UserState.clear_temp_data(user_id)
                    
                    # Получаем обновленные данные
                    product_data = products.PRODUCTS[product_name]
                    stock_text = "В наличии" if product_data['stock'] else "Нет в наличии"
                    category_name = products.get_category_name(product_data['category'])
                    
                    # Определяем текст атрибута
                    attribute_text = "обычный товар"
                    if product_data['attribute'] is True:
                        attribute_text = "можно заказать"
                    elif product_data['attribute'] is False:
                        attribute_text = "требуется уведомление"
                    
                    bot.send_message(
                        user_id,
                        f"✅ Новая цена на \"{product_name}\" - {new_price} руб/кг"
                    )
                    
                    # Показываем обновленное меню товара
                    bot.send_message(
                        user_id,
                        f"🛒 Редактирование товара:\n\n"
                        f"📝 Название: {product_name}\n"
                        f"📂 Категория: {category_name}\n"
                        f"💰 Цена: {new_price} руб/кг\n"
                        f"📦 Наличие: {stock_text}\n"
                        f"🏷️ Атрибут: {attribute_text}",
                        reply_markup=edit_product_menu_keyboard(product_name)
                    )
                    
                except ValueError:
                    bot.send_message(user_id, "❌ Пожалуйста, введите целое число!")
            return


        elif state == 'awaiting_quantity':
            handle_quantity_input(message, bot)

        elif state == 'awaiting_order_time':
            if not re.match(r'^\d{1,2}:\d{2}$', text):
                bot.send_message(user_id, '❌ Формат: ЧЧ:ММ (например: 18:00)')
                return
            UserState.set_temp_data(user_id, 'order_time', text)
            show_delivery_menu(user_id, bot)

        elif state == 'awaiting_order_date':
            if not re.match(r'^\d{2}\.\d{2}\.\d{2,4}$', text):
                bot.send_message(user_id, '❌ Формат: ДД.ММ.ГГ (например: 21.03.26)')
                return
            UserState.set_temp_data(user_id, 'order_date', text)
            show_delivery_menu(user_id, bot)

        elif state == 'awaiting_phone':
            if not text.isdigit() or len(text) < 10:
                bot.send_message(user_id, '❌ Введите корректный номер (10-15 цифр)')
                return
            update_user_phone(user_id, text)
            UserState.set_state(user_id, 'awaiting_name')
            bot.send_message(user_id, '👤 Как к вам обращаться?:', reply_markup=input_keyboard())

        elif state == 'awaiting_name':
            if not text:
                bot.send_message(user_id, '❌ Пожалуйста, укажите имя')
                return
            update_user_name(user_id, text)
            
            order_type = UserState.get_temp_value(user_id, 'order_type')
            if order_type == 'scheduled':
                UserState.set_state(user_id, 'awaiting_order_date')
                bot.send_message(user_id, '📅Укажите дату (ДД.ММ.ГГ):', reply_markup=input_keyboard())
            else:
                show_delivery_menu(user_id, bot)

        elif state == 'awaiting_address':
            if not text:
                bot.send_message(user_id, '❌ Пожалуйста, укажите адрес')
                return
            
            try:
                # Обновляем адрес и финализируем заказ
                update_user_address(user_id, text)
                handle_address_selection(user_id, text, bot)
            finally:
                # Гарантируем очистку состояния даже при ошибках
                UserState.set_state(user_id, None)
                
            # Дополнительно очищаем временные данные
            UserState.clear_temp_data(user_id)

        elif state == 'awaiting_address_confirm':
            if text == 'Да':
                user = get_user(user_id)
                finalize_order(user_id, user['address'], bot)
            elif text == 'Нет':
                UserState.set_state(user_id, 'awaiting_address')
                bot.send_message(user_id, '🏠 Укажите адрес доставки:', reply_markup=input_keyboard())

        elif state == 'awaiting_notify_phone':
            if not text.isdigit() or len(text) < 10:
                bot.send_message(user_id, '❌ Введите корректный номер')
                return
            UserState.set_temp_data(user_id, 'notify_phone', text)
            UserState.set_state(user_id, 'awaiting_notify_name')
            bot.send_message(user_id, '👤 Как вас зовут?:', reply_markup=input_keyboard())

        elif state == 'awaiting_notify_name':
            if not text:
                bot.send_message(user_id, '❌ Пожалуйста, укажите имя')
                return
            
            product_name = UserState.get_temp_value(user_id, 'notify_product_name')
            phone = UserState.get_temp_value(user_id, 'notify_phone')
            
            add_report_request(user_id, product_name, phone, text)
            bot.send_message(user_id, f"{messages['notify_request']} '{product_name}'.")
            
            admin_msg = f"📋📦 НОВЫЙ ЗАПРОС О ПОСТУПЛЕНИИ\nТовар: {product_name}\n📞Телефон: {phone}\nИмя: {text}\nДата: {datetime.now().strftime('%d.%m.%y')}"
            bot.send_message(ADMIN_ID, admin_msg)
            
            UserState.set_state(user_id, None)
            UserState.clear_temp_data(user_id)
            bot.send_message(user_id, "Главное меню:", reply_markup=main_user_menu())

    @bot.message_handler(func=lambda message: True)
    def handle_text_messages(message):
        user_id = message.from_user.id
        text = message.text.strip()
        
        # Обработка кнопки "Редактировать товары 🛍️"
        if text == 'Редактировать товары 🛍️' and user_id == ADMIN_ID:
            bot.send_message(user_id, "📁 Выберите категорию для редактирования:",
                            reply_markup=edit_categories_keyboard())

# ============ ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ============

def handle_product_selection(call, product_id, bot):
    """Обработка выбора товара"""
    user_id = call.from_user.id
    
    # Получаем товар из БД по ID
    conn = __import__('sqlite3').connect('fish.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name, stock, attribute FROM products WHERE id = ?", (product_id,))
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        bot.answer_callback_query(call.id, '❌ Товар не найден')
        return
    
    product_name, stock, attribute = result
    stock_bool = bool(stock)
    
    UserState.set_temp_data(user_id, 'selected_product_name', product_name)
    UserState.set_state(user_id, 'awaiting_quantity')
    
    if stock_bool:
        # Товар в наличии
        text = f'Вы выбрали: <b>{product_name}</b>\n\nУкажите количество в кг:'
    elif attribute == 1:  # Можно заказать
        text = f'Вы выбрали: <b>{product_name}</b>\n\n⚠️ Товар под заказ\n\nУкажите количество в кг:'
    else:  # Требуется уведомление
        text = f'{messages["no_stock_notify"]}'
        UserState.set_state(user_id, None)
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=text,
                reply_markup=notification_menu(product_name)
            )
        except:
            bot.send_message(user_id, text, reply_markup=notification_menu(product_name))
        return
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            parse_mode='HTML',
            reply_markup=back_button('back_to_categories')
        )
    except:
        bot.send_message(user_id, text, parse_mode='HTML',
                       reply_markup=back_button('back_to_categories'))

def handle_quantity_input(message, bot):
    """Обработка ввода количества"""
    user_id = message.from_user.id
    text = message.text.strip()
    
    if text == 'Назад🔙':
        UserState.set_state(user_id, None)
        UserState.clear_temp_data(user_id)
        bot.send_message(user_id, 'Выберите категорию:', reply_markup=categories_menu())
        return
    
    if text == 'Отменить❌':
        UserState.set_state(user_id, None)
        UserState.clear_temp_data(user_id)
        Cart.clear_cart(user_id)
        bot.send_message(user_id, 'Заказ отменён.', reply_markup=main_user_menu())
        return
    
    cleaned = ''.join(c for c in text if c.isdigit() or c == '.')
    
    try:
        quantity = float(cleaned)
        if quantity <= 0:
            raise ValueError()
    except:
        bot.send_message(user_id, '❌ Укажите количество числом (например: 2 или 1.5)')
        return
    
    product_name = UserState.get_temp_value(user_id, 'selected_product_name')
    product = get_product(product_name)
    
    if product:
        price = product['price']
        Cart.add_item(user_id, product_name, quantity, price)
        
        UserState.set_state(user_id, None)
        UserState.clear_temp_data(user_id)
        
        bot.send_message(user_id, f"✅ '{product_name}' добавлен в корзину👍", 
                        reply_markup=categories_menu())

def show_cart(call, bot):
    """Показать корзину"""
    user_id = call.from_user.id
    cart = Cart.get_cart(user_id)
    
    if not cart:
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=messages['empty_cart'],
                reply_markup=back_button('back_to_categories')
            )
        except:
            bot.send_message(user_id, messages['empty_cart'], 
                            reply_markup=back_button('back_to_categories'))
        return
    
    text = '🛒 Ваша корзина:\n\n'
    total = 0
    
    for product_name, item in cart.items():
        quantity = item['quantity']
        price = item['price']
        subtotal = quantity * price
        total += subtotal
        text += f"• {product_name}: {quantity} кг × {price:.0f}руб.☑ = {subtotal:.0f}₽\n"
    
    text += f"\nОбщая сумма заказа - {total:.0f} руб.✅✅✅"
    
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=text,
            reply_markup=cart_menu()
        )
    except:
        bot.send_message(user_id, text, reply_markup=cart_menu())

def handle_checkout(call, bot):
    """Оформление заказа"""
    user_id = call.from_user.id
    cart = Cart.get_cart(user_id)
    
    if not cart:
        bot.send_message(user_id, messages['empty_cart'])
        return
    
    user = get_user(user_id)
    if not user or not user.get('phone') or not user.get('name'):
        UserState.set_state(user_id, 'awaiting_phone')
        bot.send_message(user_id, '📞 Укажите ваш номер телефона:', reply_markup=input_keyboard())
    else:
        show_order_type_menu(call, bot)

def show_order_type_menu(call, bot):
    """Показать меню выбора типа заказа"""
    try:
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text='Выберите тип заказа:',
            reply_markup=order_type_menu()
        )
    except:
        bot.send_message(call.from_user.id, 'Выберите тип заказа:', 
                       reply_markup=order_type_menu())

def handle_delivery_address(call, bot, user_id):
    """Обработка выбора доставки с Inline меню"""
    user = get_user(user_id)
    
    if user and user.get('address'):
        # Используем Inline меню для подтверждения адреса
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f'🏠 Адрес: {user["address"]}?',
                reply_markup=yes_no_inline_menu()  # Используем Inline меню
            )
        except:
            bot.send_message(
                user_id,
                f'🏠 Адрес: {user["address"]}?',
                reply_markup=yes_no_inline_menu()
            )
    else:
        UserState.set_state(user_id, 'awaiting_address')
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text='🏠 Укажите адрес доставки:',
                reply_markup=input_keyboard()
            )
        except:
            bot.send_message(user_id, '🏠 Укажите адрес доставки:', 
                           reply_markup=input_keyboard())       

def show_delivery_menu(user_id, bot):
    """Показать меню доставки"""
    UserState.set_state(user_id, None)
    bot.send_message(
        user_id,
        messages['delivery_info'],
        reply_markup=delivery_menu()
    )

def finalize_order(user_id, address, bot):
    """Финализировать заказ"""
    user = get_user(user_id)
    cart = Cart.get_cart(user_id)
    temp_data = UserState.get_temp_data(user_id) or {}
    comment = temp_data.get('order_comment', '')
    
    if not cart or not user:
        bot.send_message(user_id, '❌ Ошибка при оформлении заказа')
        return  
          
     # Проверяем адрес
    if not address or address == 'None':
        # Если адрес не передан, пытаемся получить из временных данных
        address = temp_data.get('selected_address')
        if not address:
            # Если и там нет, используем сохраненный адрес пользователя или самовывоз
            address = user.get('address', 'Самовывоз')

    # Вычисляем сумму
    total = sum(item['quantity'] * item['price'] for item in cart.values())
    is_pickup = address == 'Самовывоз'
    delivery = 0 if is_pickup or total >= 1500 else 200
    final_total = total + delivery
    
    # Определяем время/дату
    order_type = temp_data.get('order_type', 'today')
    if order_type == 'today':
        time_label = '🕙время:'
        time_value = temp_data.get('order_time', '')
    else:
        time_label = '🕙Дата:'
        time_value = temp_data.get('order_date', '')
    
     
    # Формируем текст заказа
    items_text = '\n'.join([
        f"  Наименование: {name} : {item['quantity']}кг/{item['quantity']*item['price']:.0f}руб.☑"
        for name, item in cart.items()
    ])
    comment_text = f"\n💬 Комментарий: {comment}" if comment else ""
    
       # Для самовывоза показываем соответствующую информацию
    if is_pickup:
        address_line = "📍 Cамовывоз"
        delivery_line = "0 руб. (самовывоз)"
    else:
        address_line = f"{address}"
        delivery_line = f"{delivery} руб."

    order_text = (
        f"📋📦 Ваш заказ:\n"
        f"{items_text}\n"
        f"{time_label} {time_value}\n"
        f"📞Телефон: {user['phone']}\n"
        f"Имя: {user['name']}\n"
        f"Адрес доставки🏠: {address_line}\n"
        f"Сумма заказа ориентировочно: {total:.0f} руб.\n"
        f"Доставка🚛: {delivery_line}.\n"
        f"ИТОГО: {final_total:.0f}✅✅✅\n"
        f"{comment_text}"
    )
    print(f"[DEBUG] Комментарий к заказу: '{comment}'") 
    order_id = Order.add_order(
        user_id=user_id,
        items=dict(cart), 
        phone=user['phone'],
        name=user['name'],
        address=address,
        delivery=delivery,
        total=total,
        comment=comment
    )
    
    # Отправляем пользователю
    bot.send_message(
        user_id,
        f"{messages['order_thanks']}\n\n{order_text}\n\n{messages['order_confirm']}",
        reply_markup=main_user_menu()
    )

    # Отправляем админу (аналогично для админа)
    admin_address_line = "📍 Самовывоз" if is_pickup else f"{address}"
    admin_delivery_line = "0 руб. (самовывоз)" if is_pickup else f"🚛 Доставка: {delivery} руб."
    
    # Отправляем админу
    admin_order_text = (
        f"📋📦 НОВЫЙ ЗАКАЗ ‼‼‼\n"
        f"{items_text}\n"
        f"{time_label} {time_value}\n"
        f"📞Телефон: {user['phone']}\n"
        f"Имя: {user['name']}\n"
        f"Адрес доставки🏠: {admin_address_line}\n"
        f"Сумма: {total:.0f} руб.\n"
        f"Доставка🚛: {admin_delivery_line}.\n"
        f"ИТОГО: {final_total:.0f}✅✅✅\n"
        f"{comment_text}"
    )

    bot.send_message(ADMIN_ID, admin_order_text)    
    
    
    # Очищаем
    Cart.clear_cart(user_id)
    UserState.clear_temp_data(user_id)
    UserState.set_state(user_id, None)

def handle_notification_request(call, product_name, bot):
    """Обработка запроса на уведомление"""
    user_id = call.from_user.id
    user = get_user(user_id)
    
    if user and user.get('phone') and user.get('name'):
        add_report_request(user_id, product_name, user['phone'], user['name'])
        bot.answer_callback_query(call.id, f"✅ Мы сообщим о '{product_name}'!")
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f"✅ {messages['notify_request']} '{product_name}'",
                reply_markup=None
            )
        except:
            bot.send_message(user_id, f"✅ {messages['notify_request']} '{product_name}'")
        
        admin_msg = f"📋📦 НОВЫЙ ЗАПРОС\nТовар: {product_name}\n📞Телефон: {user['phone']}\nИмя: {user['name']}\nДата: {datetime.now().strftime('%d.%m.%y')}"
        bot.send_message(ADMIN_ID, admin_msg)
    else:
        UserState.set_temp_data(user_id, 'notify_product_name', product_name)
        UserState.set_state(user_id, 'awaiting_notify_phone')
        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text='📞 Укажите номер телефона:',
                reply_markup=back_button('back_to_categories')
            )
        except:
            bot.send_message(user_id, '📞 Укажите номер телефона:',
                           reply_markup=back_button('back_to_categories'))

def show_orders_by_status(bot, user_id, status):
    """Показать заказы по статусу"""
    orders = Order.get_orders_by_status(status)
    
    if not orders:
        bot.send_message(user_id, f'Нет заказов со статусом "{status}"')
        return
    
    for order in orders:
        items_text = ''
        for item_name, item_data in order['items'].items():
            quantity = item_data['quantity']
            price = item_data['price']
            items_text += f"  Наименование: {item_name} : {item_data['quantity']}кг/{item_data['quantity']*item_data['price']:.0f}руб.☑\n"
        
        order_text = (
            f"📋📦 НОВЫЙ ЗАКАЗ ‼‼‼\n"
            f"{items_text}"
            f"📞Телефон: {order.get('phone')}\n"
            f"Имя: {order.get('name')}\n"
            f"Адрес: {order.get('address')}\n"
            f"ИТОГО: {order.get('final_total', order.get('total')):.0f}руб\n"
                   )
        if order.get('comment'):
             order_text += f"\n💬 Комментарий: {order['comment']}\n"
       
        
        if status == 'активный':
            bot.send_message(user_id, order_text, reply_markup=order_action_buttons(order['order_id']))
        else:
            status_text = messages['completed'] if status == 'выполненый' else messages['cancelled']
            bot.send_message(user_id, order_text + f"\n{status_text}\n____________________")
    
    bot.send_message(user_id, "Назад в меню:", reply_markup=back_button())

def show_users_list(bot, user_id):

    """Показать список пользователей"""
    users = load_users()
    
    text = f"Общее количество пользователей: {len(users)}\n\n"
    
    for user in users:
        count = Order.get_user_orders_count(user['id'])
        text += f'"name": "{user.get("name") or user.get("first_name")}", количество заказов: {count}\n'
    
    bot.send_message(user_id, text, reply_markup=back_button())


