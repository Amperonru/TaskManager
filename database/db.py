import sqlite3
import os

DB_PATH = "task_manager.db"
SQL_SCRIPT_PATH = "database/init_db.sql"

def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection

def init_db():
    """Инициализация базы данных (создание таблиц)"""
    if not os.path.exists(SQL_SCRIPT_PATH):
        print(f"Ошибка: Файл {SQL_SCRIPT_PATH} не найден!")
        return

    with get_connection() as connection:
        with open(SQL_SCRIPT_PATH, "r", encoding="utf-8") as f:
            sql_script = f.read()
        connection.executescript(sql_script)
    print("База данных успешно инициализирована.")



def create_user(username, email, password):
    """Создает нового пользователя и возвращает его ID"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO users (username, email, password)
            VALUES (?, ?, ?)
        """, (username, email, password))
        connection.commit()
        return cursor.lastrowid




def create_category(name, user_id):
    """Создает категорию для конкретного пользователя"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO categories (name, user_id)
            VALUES (?, ?)
        """, (name, user_id))
        connection.commit()
        return cursor.lastrowid



def create_task(title, description, user_id, category_id=None, status='new', priority='medium'):
    """Добавляет новую задачу"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO tasks (title, description, status, priority, user_id, category_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, description, status, priority, user_id, category_id))
        connection.commit()
        return cursor.lastrowid

def get_user_tasks(user_id):
    """Возвращает список всех задач конкретного пользователя"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM tasks WHERE user_id = ?", (user_id,))
        return [dict(row) for row in cursor.fetchall()]

def update_task_status(task_id, new_status):
    """Обновляет статус задачи"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE tasks 
            SET status = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (new_status, task_id))
        connection.commit()

def delete_task(task_id):
    """Удаляет задачу по её ID"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        connection.commit()



if __name__ == "__main__":
    print("--- 1. Инициализация БД ---")
    init_db()

    print("\n--- 2. Добавление записей ---")
    user_id = create_user("Ivan", "ivan@example.com", "qwerty12345")
    print(f"Создан пользователь с ID: {user_id}")

    cat_id = create_category("Учеба", user_id)
    print(f"Создана категория 'Учеба' с ID: {cat_id}")

    task1_id = create_task(
        title="Написать курсовую",
        description="Сделать введение и первую главу",
        user_id=user_id,
        category_id=cat_id,
        priority="high"
    )
    task2_id = create_task(
        title="Сходить в магазин",
        description="Купить молоко и хлеб",
        user_id=user_id,
        category_id=None 
    )
    print(f"Созданы задачи с ID: {task1_id} и {task2_id}")

    print("\n--- 3. Получение списка задач ---")
    tasks = get_user_tasks(user_id)
    for t in tasks:
        print(f"[ID: {t['id']}] {t['title']} | Статус: {t['status']} | Приоритет: {t['priority']}")

    print("\n--- 4. Обновление задачи ---")
    print(f"Переводим задачу '{tasks[0]['title']}' в статус 'in_progress'")
    update_task_status(task1_id, "in_progress")
    
    tasks_after_update = get_user_tasks(user_id)
    print(f"Новый статус: {tasks_after_update[0]['status']}")

    print("\n--- 5. Удаление задачи ---")
    print(f"Удаляем задачу '{tasks_after_update[1]['title']}' (ID: {task2_id})")
    delete_task(task2_id)

    print("\n--- Итоговый список задач ---")
    final_tasks = get_user_tasks(user_id)
    for t in final_tasks:
         print(f"[ID: {t['id']}] {t['title']} | Статус: {t['status']}")

    print("\nТретий этап успешно завершен! :)")