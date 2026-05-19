from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Literal
from database import db

app = FastAPI(title="Task Manager API")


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