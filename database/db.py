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
    if not os.path.exists(SQL_SCRIPT_PATH):
        print(f"Ошибка: Файл {SQL_SCRIPT_PATH} не найден!")
        return

    with get_connection() as connection:
        with open(SQL_SCRIPT_PATH, "r", encoding="utf-8") as f:
            sql_script = f.read()
        connection.executescript(sql_script)
    print("База данных успешно инициализирована.")


def create_user(username, email, password):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO users (username, email, password)
            VALUES (?, ?, ?)
        """, (username, email, password))
        connection.commit()
        return cursor.lastrowid
def get_user_by_email(email):
    """Ищет пользователя по email (нужно для входа)"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        return dict(row) if row else None

def get_user_by_id(user_id):
    """Ищет пользователя по ID (нужно для профиля)"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None




def create_category(name, user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO categories (name, user_id)
            VALUES (?, ?)
        """, (name, user_id))
        connection.commit()
        return cursor.lastrowid



def create_task(title, description, user_id, category_id=None, status='new', priority='medium'):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO tasks (title, description, status, priority, user_id, category_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (title, description, status, priority, user_id, category_id))
        connection.commit()
        return cursor.lastrowid
    
def get_task_by_id(task_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None

def get_user_tasks(user_id, category_id=None):
    """Возвращает список задач пользователя (с опциональным фильтром по категории)"""
    with get_connection() as connection:
        cursor = connection.cursor()
        # Если передали категорию, фильтруем по ней
        if category_id:
            cursor.execute("SELECT * FROM tasks WHERE user_id = ? AND category_id = ?", (user_id, category_id))
        else:
            cursor.execute("SELECT * FROM tasks WHERE user_id = ?", (user_id,))
            
        return [dict(row) for row in cursor.fetchall()]

def update_task_full(task_id, title, description, status, priority, category_id):
    """Обновляет все поля задачи сразу"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("""
            UPDATE tasks 
            SET title = ?, description = ?, status = ?, priority = ?, category_id = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (title, description, status, priority, category_id, task_id))
        connection.commit()
def delete_task(task_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        connection.commit()

def get_user_categories(user_id):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM categories WHERE user_id = ?", (user_id,))
        return [dict(row) for row in cursor.fetchall()]
    
def delete_category(category_id):
    """Удаляет категорию (задачи автоматически станут 'Без категории' благодаря ON DELETE SET NULL)"""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        connection.commit()


if __name__ == "__main__":
    init_db()
    user_id = create_user("Ivan", "ivan@example.com", "qwerty12345")
    print(f"Создан пользователь с ID: {user_id}")