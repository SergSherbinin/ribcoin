import logging
import telebot
import signal
import time
import threading
from dotenv import load_dotenv
from app.handlers import register_handlers
from app.init_fish_db import init_database, sync_products_from_file
from app.daily_raport import start_scheduler
from config import ADMIN_ID, BOT_TOKEN



logging.basicConfig(level=logging.INFO)
stop_flag = False

def signal_handler(sig, frame):
    global stop_flag
    print("\n🛑 Получен сигнал остановки (Ctrl + C)...")
    stop_flag = True

# Регистрируем обработчики сигналов
signal.signal(signal.SIGINT, signal_handler)   # Ctrl + C
signal.signal(signal.SIGTERM, signal_handler)  # Убийство процесса (например, из Docker/системы

def run_polling(bot):
    """Запускает polling в отдельном потоке"""
    print("🔄 Запуск polling в отдельном потоке...")
    try:
        bot.polling(non_stop=False, interval=3, timeout=20)
    except Exception as e:
        logging.error(f"❌ Ошибка polling: {e}")
    print("✅ polling завершён")

def main():
    print("🤖 Инициализация базы данных...")
    init_database()
    sync_products_from_file()
    print("✅ База данных готова")

    bot = telebot.TeleBot(token=BOT_TOKEN)
    bot.remove_webhook()
    register_handlers(bot)
    start_scheduler(bot)

    print(f"🤖 Бот запущен... (ID админа: {ADMIN_ID})")
    print("📅 Ежедневный отчёт активных заказов запланирован на 10:00 по Екатеринбургу.")
    print("🟢 Бот готов к работе. Ждём сообщений...")

    # Запускаем polling в отдельном потоке
    polling_thread = threading.Thread(target=run_polling, args=(bot,), daemon=True)
    polling_thread.start()

    # Главный поток — ждёт флага остановки
    while not stop_flag:
        time.sleep(0.5)  # Маленькая пауза, чтобы не грузить CPU

    # Чистое завершение
    print("🛑 Остановка бота...")
    bot.stop_polling()  # Попытка корректно остановить polling
    polling_thread.join(timeout=5)  # Ждём завершения потока до 5 секунд
    if polling_thread.is_alive():
        print("⚠️ Поток polling не завершился — принудительное завершение...")
    print("👋 Бот остановлен.")

if __name__ == '__main__':
   
    main()
    