from asyncio import tasks
from urllib import request

from fastapi import FastAPI, HTTPException, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from typing import Optional, Literal
from database import db

app = FastAPI(title="Task Manager API")

templates = Jinja2Templates(directory="templates")



class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=100, description="Краткое название задачи")
    description: Optional[str] = Field(None, max_length=300, description="Подробное описание")
    user_id: int = Field(..., gt=0, description="ID пользователя (больше 0)")
    category_id: Optional[int] = Field(None, gt=0)
    
    priority: Literal['low', 'medium', 'high'] = Field('medium', description="Приоритет задачи")

class TaskUpdate(BaseModel):
    status: Literal['new', 'in_progress', 'done'] = Field(..., description="Новый статус задачи")




@app.get("/tasks/")
def get_tasks(user_id: int):
    tasks = db.get_user_tasks(user_id)
    return {"tasks": tasks}

@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    task = db.get_task_by_id(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return {"task": task}

@app.post("/tasks/")
def create_task(task: TaskCreate):
   
    task_id = db.create_task(
        title=task.title,
        description=task.description,
        user_id=task.user_id,
        category_id=task.category_id,
        priority=task.priority
    )
    return {"message": "Задача создана", "task_id": task_id}

@app.put("/tasks/{task_id}")
def update_task(task_id: int, task_data: TaskUpdate):
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    db.update_task_status(task_id, task_data.status)
    return {"message": f"Статус задачи {task_id} обновлен на {task_data.status}"}

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
        
    db.delete_task(task_id)
    return {"message": f"Задача {task_id} удалена"}


@app.get("/", response_class=HTMLResponse)
def index(request: Request, category_id: Optional[int] = None):
    """Главная страница: список задач, фильтрация и статистика (Этап 7)"""
    user_id = 1 
    
    # 1. Получаем задачи (с фильтром, если он есть)
    tasks = db.get_user_tasks(user_id, category_id)
    
    # 2. Получаем категории пользователя для бокового меню
    categories = db.get_user_categories(user_id)
    
    # 3. Считаем простую статистику
    total_tasks = len(tasks)
    done_tasks = sum(1 for task in tasks if task['status'] == 'done')
    
    return templates.TemplateResponse(request, "dashboard.html", {
        "request": request, 
        "tasks": tasks,
        "categories": categories,
        "current_category_id": category_id,
        "total_tasks": total_tasks,
        "done_tasks": done_tasks
    })
@app.get("/ui/task/new", response_class=HTMLResponse)
def new_task_page(request: Request):
    """Страница с формой создания новой задачи"""
    user_id = 1
    categories = db.get_user_categories(user_id)
    return templates.TemplateResponse(request, "task_form.html", {"request": request, "categories": categories})

@app.get("/ui/task/{task_id}", response_class=HTMLResponse)
def task_detail_page(request: Request, task_id: int):
    """Страница просмотра и полного редактирования одной задачи"""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    # Получаем категории, чтобы вывести их в выпадающем списке при редактировании
    user_id = 1
    categories = db.get_user_categories(user_id)
    
    return templates.TemplateResponse(request, "task_detail.html", {"request": request, "task": task, "categories": categories})

@app.post("/ui/task/{task_id}/update")
def update_task_full_from_form(
    task_id: int, 
    title: str = Form(...),
    description: Optional[str] = Form(None),
    status: str = Form(...),
    priority: str = Form(...),
    category_id: Optional[int] = Form(None)
):
    """Обработка формы полного редактирования задачи"""
    db.update_task_full(task_id, title, description, status, priority, category_id)
    # Перенаправляем на главную, чтобы пользователь понял, что всё сохранилось
    return RedirectResponse(url="/", status_code=303)

@app.post("/ui/task/{task_id}/delete")
def delete_task_from_form(task_id: int):
    """Обработка кнопки удаления задачи"""
    db.delete_task(task_id)
    # Перенаправляем на главную, так как задачи больше нет
    return RedirectResponse(url="/", status_code=303)


@app.post("/ui/task/new")
def create_task_from_form(
    title: str = Form(...),
    description: Optional[str] = Form(None),
    priority: str = Form(...),
    category_id: Optional[int] = Form(None)  # <-- Добавили прием категории

):
    """Обработка данных из HTML-формы и создание задачи"""
    user_id = 1  # Хардкодим нашего пользователя на время разработки
    
    # Создаем задачу в базе данных
    db.create_task(
        title=title,
        description=description,
        user_id=user_id,
        category_id=category_id,  # Используем выбранную категорию
        priority=priority
    )
    
    # После успешного создания перенаправляем пользователя на главную (Дашборд)
    # status_code 303 нужен для того, чтобы после POST запроса браузер сделал GET запрос на главную
    return RedirectResponse(url="/", status_code=303)

@app.post("/ui/category/new")
def create_category_from_form(name: str = Form(...)):
    user_id = 1
    db.create_category(name, user_id)
    # Возвращаемся на главную
    return RedirectResponse(url="/", status_code=303)

@app.post("/ui/category/{category_id}/delete")
def delete_category_from_form(category_id: int):
    """Обработка кнопки удаления категории"""
    db.delete_category(category_id)
    # Перенаправляем на "Все задачи", так как старой категории больше нет
    return RedirectResponse(url="/", status_code=303)

