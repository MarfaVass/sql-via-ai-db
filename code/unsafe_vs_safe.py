# -*- coding: utf-8 -*-
"""
unsafe_vs_safe.py — мини-демо SQL-инъекции из ДЗ урока VPc04.

Показывает ДВА способа подставить данные пользователя в SQL-запрос:

1) НЕБЕЗОПАСНО — конкатенация (f-string): строка от пользователя вклеивается
   прямо в текст запроса и исполняется как SQL.
   Риск: атакующий вводит  ' OR 1=1; --  — условие пароля «отключается»,
   запрос возвращает ВСЕ строки таблицы. В варианте похуже вместо этого
   прилетает  '; DROP TABLE users; --  и таблицы больше нет.

2) БЕЗОПАСНО — параметризованный запрос с плейсхолдером ?:
   sqlite3 подставляет значение как ПАРАМЕТР, оно не может «сломать»
   структуру запроса — кавычки, точки с запятой и комментарии из ввода
   остаются просто текстом значения.

Демонстрация сделана только на операции чтения (SELECT), база не меняется.
Запуск: python unsafe_vs_safe.py
"""

import sqlite3
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "..", "sql", "homework_c04.db")


def show(title, rows):
    print(title)
    for name, phone in rows:
        print(f"    {name:<12} телефон: {phone}")
    print(f"    -> {len(rows)} строк(и)\n")


def main():
    # форсируем UTF-8, чтобы кириллица не ломалась в терминале Windows
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if not os.path.exists(DB_PATH):
        print("Не найдена база homework_c04.db — сначала запусти seed.py")
        return
    conn = sqlite3.connect(DB_PATH)
    conn.isolation_level = None  # читаем autocommit-ом, базу не меняем
    cur = conn.cursor()

    # Вспомогательная таблица «пользователей» для симуляции входа по паролю
    cur.execute("CREATE TEMP TABLE users (name TEXT, passcode TEXT, phone TEXT)")
    cur.executemany("INSERT INTO users VALUES (?, ?, ?)", [
        ("Анна",   "kitten42",   "+7 900 111-22-33"),
        ("Борис",  "qwerty123",  "+7 900 222-33-44"),
    ])

    print("=" * 62)
    print("Сценарий: форма входа. Пользователь вводит логин и «пароль».")
    print("Нормальный ввод: name='Анна', passcode='kitten42'")
    print("=" * 62, "\n")

    name_input = "Анна"
    pass_input = "kitten42"

    # ---------- СПОСОБ 1: небезопасная конкатенация (f-string) ----------
    # ЭТО ПЛОХО: строка пользователя является частью исполняемого SQL-текста.
    query = (f"SELECT name, phone FROM users "
             f"WHERE name = '{name_input}' AND passcode = '{pass_input}'")
    print("[НЕБЕЗОПАСНО] SQL после конкатенации:")
    print(f"    {query}\n")
    show("    Результат:", cur.execute(query).fetchall())

    # ---------- СПОСОБ 2: параметризованный запрос (?) ----------
    # ЭТО ХОРОШО: значение передаётся отдельно от SQL-текста.
    query = ("SELECT name, phone FROM users "
             "WHERE name = ? AND passcode = ?")
    print("[БЕЗОПАСНО] тот же запрос с плейсхолдерами ?:")
    print(f"    {query}")
    show("    Результат:", cur.execute(query, (name_input, pass_input)).fetchall())

    # ------------------- Теперь атака -------------------
    print("=" * 62)
    print("Атака: злоумышленник ввёл в поле «пароль» строку")
    print("    ' OR 1=1; --")
    print("=" * 62, "\n")
    name_input = "Анна"
    pass_input = "' OR 1=1; --"

    # СПОСОБ 1 на атакованном вводе
    query = (f"SELECT name, phone FROM users "
             f"WHERE name = '{name_input}' AND passcode = '{pass_input}'")
    print("[НЕБЕЗОПАСНО] SQL после конкатенации:")
    print(f"    {query}\n")
    print("    Итог: условие завершилось раньше, добавилось OR 1=1 (всегда"
          "\n    истинно), парольная проверка закомментирована --")
    show("    Результат: ВЫВЕЛИСЬ ВСЕ ПОЛЬЗОВАТЕЛИ:", cur.execute(query).fetchall())

    # СПОСОБ 2 на том же атакованном вводе
    query = ("SELECT name, phone FROM users "
             "WHERE name = ? AND passcode = ?")
    print("[БЕЗОПАСНО] строка ' OR 1=1; -- стала просто СТРОКОЙ-паролем:")
    print(f"    {query}")
    print("    Итог: пользователя с таким «паролем» нет, доступ не получен")
    show("    Результат:", cur.execute(query, (name_input, pass_input)).fetchall())

    conn.close()
    print("Вывод: данные пользователя в SQL никогда не конкатенируй —")
    print("только параметризованные запросы с плейсхолдерами ? (sqlite3).")


if __name__ == "__main__":
    main()
