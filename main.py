

from fastapi import FastAPI, HTTPException, Request, Form, Response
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



def get_current_user_id(request: Request):
    """Помощник: достает ID пользователя из куки. Если нет - возвращает None"""
    user_id = request.cookies.get("user_id")
    return int(user_id) if user_id else None

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request,"register.html", {"request": request})

@app.post("/register")
def register_post(request: Request, username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    # Проверяем, не занят ли email
    if db.get_user_by_email(email):
        return templates.TemplateResponse(request, "register.html", {"request": request, "error": "Этот email уже занят"})
    
    # Создаем пользователя
    user_id = db.create_user(username, email, password)
    
    # Автоматически логиним (ставим куки) и перекидываем на главную
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="user_id", value=str(user_id))
    return response

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {"request": request})

@app.post("/login")
def login_post(request: Request, email: str = Form(...), password: str = Form(...)):
    user = db.get_user_by_email(email)
    
    # Проверяем пароль (в реальном проекте тут нужно хэширование, но для 1 курса пойдет и так)
    if not user or user['password'] != password:
        return templates.TemplateResponse(request, "login.html", {"request": request, "error": "Неверный email или пароль"})
    
    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="user_id", value=str(user['id']))
    return response

@app.get("/logout")
def logout():
    """Выход: удаляем куки и кидаем на страницу входа"""
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("user_id")
    return response

@app.get("/profile", response_class=HTMLResponse)
def profile_page(request: Request):
    user_id = get_current_user_id(request)
    if not user_id:
        return RedirectResponse(url="/login", status_code=303)
        
    user = db.get_user_by_id(user_id)
    return templates.TemplateResponse(request, "profile.html", {"request": request, "user": user})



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
    user_id = get_current_user_id(request)
    if not user_id:
        # Если не авторизован - выкидываем на страницу входа
        return RedirectResponse(url="/login", status_code=303)
    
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
    user_id = get_current_user_id(request)
    if not user_id: return RedirectResponse(url="/login", status_code=303)
        
    categories = db.get_user_categories(user_id)
    return templates.TemplateResponse(request, "task_form.html", {"request": request, "categories": categories})

@app.get("/ui/task/{task_id}", response_class=HTMLResponse)
def task_detail_page(request: Request, task_id: int):
    user_id = get_current_user_id(request)
    if not user_id: return RedirectResponse(url="/login", status_code=303)
        
    task = db.get_task_by_id(task_id)
    if not task or task['user_id'] != user_id: # Защита от просмотра чужих задач
        raise HTTPException(status_code=404, detail="Задача не найдена")
    
    categories = db.get_user_categories(user_id)
    return templates.TemplateResponse(request, "task_detail.html", {"request": request, "task": task, "categories": categories})

@app.post("/ui/task/{task_id}/update")
def update_task_full_from_form(
     request: Request, task_id: int, title: str = Form(...), description: Optional[str] = Form(None),
    status: str = Form(...), priority: str = Form(...), category_id: Optional[int] = Form(None)
):
    if get_current_user_id(request): db.update_task_full(task_id, title, description, status, priority, category_id)
    return RedirectResponse(url="/", status_code=303)

@app.post("/ui/task/{task_id}/delete")
def delete_task_from_form(request: Request, task_id: int):
    if get_current_user_id(request): db.delete_task(task_id)
    return RedirectResponse(url="/", status_code=303)


@app.post("/ui/task/new")
def create_task_from_form(
    request: Request, title: str = Form(...), description: Optional[str] = Form(None),
    priority: str = Form(...), category_id: Optional[int] = Form(None)
):
    user_id = get_current_user_id(request)
    if user_id: db.create_task(title, description, user_id, category_id, priority=priority)
    return RedirectResponse(url="/", status_code=303)

@app.post("/ui/category/new")
def create_category_from_form(request: Request, name: str = Form(...)):
    user_id = get_current_user_id(request)
    if user_id: db.create_category(name, user_id)
    return RedirectResponse(url="/", status_code=303)

@app.post("/ui/category/{category_id}/delete")
def delete_category_from_form(request: Request, category_id: int):
    """Обработка кнопки удаления категории"""
    if get_current_user_id(request): db.delete_category(category_id)
    return RedirectResponse(url="/", status_code=303)
