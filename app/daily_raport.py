
import json
import os
import pytz
from datetime import datetime
from collections import defaultdict
from apscheduler.schedulers.background import BackgroundScheduler
from config import ADMIN_ID


def load_orders():
    """Безопасно загружает словарь orders из dialogs.json"""
    DIALOGS_FILE = "dialogs.json"
    if not os.path.exists(DIALOGS_FILE):
        print(f"❌ Файл {DIALOGS_FILE} не найден!")
        return {}

    try:
        with open(DIALOGS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, dict) and "orders" in data:
                return data["orders"]
            elif isinstance(data, dict):
                return data
            else:
                print(f"⚠️ Неверная структура JSON в {DIALOGS_FILE}")
                return {}
    except json.JSONDecodeError as e:
        print(f"❌ Ошибка чтения JSON: {e}")
        return {}
    except Exception as e:
        print(f"❌ Неизвестная ошибка при загрузке {DIALOGS_FILE}: {e}")
        return {}

def send_daily_raport(bot):
    """Отправляет ежедневный отчёт админу. Вызывается из scheduler."""
    try:
        orders = load_orders()

        # Фильтруем только активные заказы
        active_orders = []
        for date_str, users in orders.items():
            if not isinstance(users, dict):
                continue
            for user_id, user_orders in users.items():
                if not isinstance(user_orders, dict):
                    continue
                for order_id, order in user_orders.items():
                    if not isinstance(order, dict):
                        continue
                    if order.get("status") == "активный":
                        order["date"] = date_str
                        active_orders.append(order)

        if not active_orders:
            bot.send_message(
                chat_id=ADMIN_ID,
                text=f"📝 Утренний отчёт ({datetime.now().strftime('%d.%m.%Y')})\nАктивных заказов нет."
            )
            return

        # Группируем по дате
        orders_by_date = defaultdict(list)
        for order in active_orders:
            orders_by_date[order["date"]].append(order)

        # Формируем отчёт
        raport_lines = []
        for date, daily_orders in orders_by_date.items():
            raport_lines.append(f"Заявки на {date}:\n")
            for i, order in enumerate(daily_orders, 1):
                items_text = ""
                items = order.get("items", {})
                if not isinstance(items, dict):
                    continue
                for item_name, item_data in items.items():
                    if not isinstance(item_data, dict):
                        continue
                    qty = item_data.get("quantity", 0)
                    price = item_data.get("price", 0)
                    total_item = qty * price
                    items_text += f"  {item_name} : {qty}кг/{total_item:.0f}руб.☑\n"

                phone = order.get("phone", "—")
                name = order.get("name", "—")
                address = order.get("address", "—")
                delivery = order.get("delivery", 0)
                final_total = order.get("total", 0)

                delivery_type = "доставка" if delivery > 0 else "Самовывоз"
                delivery_text = f"  {delivery_type}: {delivery}руб."

                raport_lines.append(
                    f"{i}. {items_text.strip()}\n"
                    f"  {address}\n"
                    f"  {delivery_text}\n"
                    f"  📞{phone}\n"
                    f"  {name}\n"
                    f"  ИТОГО:{final_total:.0f}руб.\n"
                )

            raport_lines.append("")  # Пустая строка между датами

        full_raport = "\n".join(raport_lines).strip()

        bot.send_message(
            chat_id=ADMIN_ID,
            text=f"📝 Утренний отчёт ({datetime.now().strftime('%d.%m.%Y')})\n\n{full_raport}"
        )
        print(f"✅ Утренний отчёт отправлен админу {ADMIN_ID} на {datetime.now()}")

    except Exception as e:
        print(f"❌ Ошибка при отправке утреннего отчёта: {e}")
        bot.send_message(
            chat_id=ADMIN_ID,
            text=f"⚠️ Ошибка генерации утреннего отчёта: {str(e)}"
            )
        
        # --- Планировщик ежедневного отчёта ---
def start_scheduler(bot):
    tz = pytz.timezone('Asia/Yekaterinburg')
    scheduler = BackgroundScheduler(timezone=tz)
    scheduler.add_job(
        send_daily_raport,          
        'cron',
        hour=10,
        minute=0,
        second=0,
        id='daily_raport_job',
        replace_existing=True,
        args=[bot]  # 🔥 Передаём бота как аргумент!
    )
    scheduler.start()
    print("📅 Ежедневный отчёт активных заказов запланирован на 10:00 по Екатеринбургу.")