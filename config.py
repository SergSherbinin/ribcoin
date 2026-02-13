
import os
from dotenv import load_dotenv


print("Текущая директория:", os.getcwd())  # ← Добавьте это
print("Файл .env существует?", os.path.exists('.env'))  # ← Добавьте это
# ✅ ЗАГРУЖАЕМ .env ЗДЕСЬ — ОДИН РАЗ, ПРИ ИМПОРТЕ
load_dotenv()

# ✅ ИЗВЛЕКАЕМ ВСЁ СЮДА — И ВСЕ МОДУЛИ БЕРУТ ИЗ ЭТОГО ФАЙЛА
BOT_TOKEN = os.getenv('TOKEN')
ADMIN_ID = int(os.getenv('ADMIN_ID'))
PHONE = os.getenv('PHONE')

print(f"BOT_TOKEN = '{BOT_TOKEN}'")  # ← Увидите, если None — значит, не загрузилось
print(f"ADMIN_ID = {ADMIN_ID}")

# ✅ ПРОВЕРКА — если не задано — падаем сразу
if not BOT_TOKEN:
    raise ValueError("❌ BOT_TOKEN не найден в .env")
if not ADMIN_ID:
    raise ValueError("❌ ADMIN_ID не найден в .env")