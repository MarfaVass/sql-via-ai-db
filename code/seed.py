# -*- coding: utf-8 -*-
"""
seed.py — подготовка БД для ДЗ урока VPc04 (Работа с SQL через AI).

Создаёт файл homework_c04.db (SQLite) рядом с папкой sql_via_ai_c04
и заполняет таблицы:
  products — 105 товаров (name, description, category, price, sku)
  orders   — 110 заказов (product_id FK -> products.id, quantity, order_date)

SKU всех товаров начинаются с префикса "ABC-" (это нужно для демонстрации
поиска UPPER(sku) LIKE 'ABC%' в ДЗ).

Запуск: python seed.py  (база создаётся заново при каждом запуске)
"""

import os
import random
import sqlite3
import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "..", "sql", "homework_c04.db")

random.seed(2026)  # фиксированный seed — база каждый раз одинаковая

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT,
    category    TEXT,
    price       REAL,
    sku         TEXT UNIQUE
);

CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER,
    quantity   INTEGER,
    order_date DATE,
    FOREIGN KEY (product_id) REFERENCES products(id)
);
"""

CATEGORIES = {
    "Электроника": [
        "Смартфон", "Наушники", "Монитор", "Клавиатура", "Мышь", "Wi-Fi роутер",
        "Веб-камера", "Флешка", "Пауэрбанк", "Внешний диск", "Колонка", "Часы",
    ],
    "Книги": [
        "Роман", "Справочник", "Учебник", "Сборник стихов", "Детектив",
        "Биография", "Атлас", "Книга рецептов",
    ],
    "Дом": [
        "Чайник", "Торшер", "Ковер", "Часы настенные", "Полотенце", "Картина",
        "Ваза", "Зеркало",
    ],
    "Продукты": [
        "Чай", "Кофе", "Мёд", "Оливковое масло", "Мука", "Крупа", "Пряники",
    ],
    "Одежда": [
        "Футболка", "Худи", "Куртка", "Кепка", "Джинсы", "Носки", "Шарф",
    ],
    "Спорт": [
        "Скакалка", "Гантели", "Коврик для йоги", "Мяч", "Ракетка", "Бутылка для воды",
    ],
}

DESCRIPTIONS = {
    "Электроника": "Гарантия 12 месяцев, официальная поставка.",
    "Книги": "Печать 2024 года, мягкая обложка.",
    "Дом": "Уютная новинка для дома, приятный текстиль.",
    "Продукты": "Качественный сертифицированный продукт.",
    "Одежда": "Размерная сетка 42–54, хлопок.",
    "Спорт": "Для тренировок дома и в зале.",
}


def gen_products(n=105):
    models = []
    for cat, names in CATEGORIES.items():
        for name in names:
            models.append((cat, name))
    random.shuffle(models)

    products = []
    for i in range(n):
        cat, base = models[i % len(models)]
        model_number = random.randint(1, 999)
        name = f"{base} {base[0]}X-{model_number}"
        # цены намеренно размазаны: часть дешёвая (<500, для UPDATE «Распродажа»),
        # часть дороже 4000 (для SELECT WHERE price > 4000)
        price = round(random.choice([
            random.uniform(99, 499),     # дешёвый сегмент
            random.uniform(500, 3999),   # средний
            random.uniform(4000, 25000), # дорогой
        ]), 2)
        products.append((
            name,
            DESCRIPTIONS[cat],
            cat,
            price,
            f"ABC-{i + 1:04d}",  # ABC-0001, ABC-0002, ... — уникальный артикул
        ))
    return products


def gen_orders(products, n=110):
    """Случайные заказы за последние 90 дней."""
    today = datetime.date.today()
    orders = []
    for _ in range(n):
        pid = random.randint(1, len(products))
        qty = random.randint(1, 5)
        days_ago = random.randint(0, 89)
        date = today - datetime.timedelta(days=days_ago)
        orders.append((pid, qty, date.isoformat()))
    return orders


def main():
    db_path = os.path.abspath(DB_PATH)
    if os.path.exists(db_path):
        os.remove(db_path)  # всегда чистый прогон

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript(SCHEMA)

    products = gen_products()
    cur.executemany(
        "INSERT INTO products (name, description, category, price, sku) "
        "VALUES (?, ?, ?, ?, ?)",
        products,
    )

    orders = gen_orders(products)
    cur.executemany(
        "INSERT INTO orders (product_id, quantity, order_date) VALUES (?, ?, ?)",
        orders,
    )

    conn.commit()

    cur.execute("SELECT COUNT(*) FROM products")
    p_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM orders")
    o_count = cur.fetchone()[0]
    cur.execute("SELECT category, COUNT(*), ROUND(AVG(price), 2) FROM products GROUP BY category")
    stats = cur.fetchall()

    conn.close()

    print(f"База создана:  {db_path}")
    print(f"Товаров:       {p_count}")
    print(f"Заказов:       {o_count}")
    print("По категориям (категория | шт | средняя цена):")
    for cat, cnt, avg in stats:
        print(f"  {cat:<12} {cnt:>4}   {avg:>10}")


if __name__ == "__main__":
    main()
