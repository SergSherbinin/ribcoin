# add_product.py

import sqlite3
from app.text import (product_groops, fish_hot, fish_hot_price, fish_cold, fish_cold_price, fish_cooling, 
                  fish_cooling_price, fish_frozen, fish_frozen_price, fish_dry, fish_dry_price,
                  fish_other, fish_other_price)

def add_all_products():
    conn = sqlite3.connect('fish.db')
    cursor = conn.cursor()

    # 1. Добавляем категории
    for category_name in product_groops:
        cursor.execute("INSERT OR IGNORE INTO categories (name) VALUES (?)", (category_name,))

    # 2. Связка: товары и цены
    groups_data = [
        (fish_hot, fish_hot_price, 'Рыба горячего копчения'),
        (fish_cold, fish_cold_price, 'Рыба холодного копчения'),
        (fish_cooling, fish_cooling_price, 'Охлажденная рыба'),
        (fish_frozen, fish_frozen_price, 'Св/мороженая рыба'),
        (fish_dry, fish_dry_price, 'Вяленая рыба'),
        (fish_other, fish_other_price, 'Другое')
    ]

    for products, prices, category_name in groups_data:
        cursor.execute("SELECT id FROM categories WHERE name = ?", (category_name,))
        category_id = cursor.fetchone()[0]

        for name, price in zip(products, prices):
            # Устанавливаем availability и attribute
            if name in ['Чебак охл.', 'Чебак св/м', 'Окунь вял']:
                availability = "нет в наличии"
                attribute = "сообщить❌📢"
            elif name in ['Судак х/к', 'Пелядь х/к']:  # примеры, которые ты хочешь "заказать✔📋"
                availability = "нет в наличии"
                attribute = "заказать✔📋"
            else:
                availability = "в наличии"
                attribute = None  # в наличии — атрибут не нужен

            cursor.execute("""
                INSERT INTO products (name, category_id, description, availability, attribute)
                VALUES (?, ?, ?, ?, ?)
            """, (name, category_id, f"{name} ({category_name})", availability, attribute))

            product_id = cursor.lastrowid
            cursor.execute("""
                INSERT INTO stocks (product_id, quantity, price_per_kg, expiry_date)
                VALUES (?, 10.0, ?, '2026-12-31')
            """, (product_id, float(price)))

    conn.commit()
    print("✅ Все товары успешно добавлены в базу fish.db!")
    conn.close()

if __name__ == "__main__":
    add_all_products()
