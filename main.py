from datetime import datetime
from fastapi import FastAPI, HTTPException

# Метаданные приложения отображаются в Swagger UI и GET /.
app = FastAPI(
    title="ToDo API — Матрица Эйзенхауэра",
    description="API для получения и анализа списка учебных задач.",
    version="1.0.0",
    contact={"name": "Латыпов Владислав Витальевич"},
)

QUADRANTS = ("Q1", "Q2", "Q3", "Q4")
STATUSES = ("completed", "pending")

# Четыре тестовые записи. В первой практике храним их в памяти.
tasks_db = [
    {
        "id": 1,
        "title": "Сдать проект по FastAPI",
        "description": "Завершить разработку API и написать документацию",
        "is_important": True,
        "is_urgent": True,
        "quadrant": "Q1",
        "completed": False,
        "created_at": datetime.now()
    },
    {
        "id": 2,
        "title": "Изучить SQLAlchemy",
        "description": "Прочитать документацию и попробовать примеры",
        "is_important": True,
        "is_urgent": False,
        "quadrant": "Q2",
        "completed": False,
        "created_at": datetime.now()
    },
    {
        "id": 3,
        "title": "Сходить на лекцию",
        "description": None,
        "is_important": False,
        "is_urgent": True,
        "quadrant": "Q3",
        "completed": False,
        "created_at": datetime.now()
    },
    {
        "id": 4,
        "title": "Посмотреть сериал",
        "description": "Новый сезон любимого сериала",
        "is_important": False,
        "is_urgent": False,
        "quadrant": "Q4",
        "completed": True,
        "created_at": datetime.now()
    },
]


@app.get("/", tags=["Информация"], summary="Информация об API")
async def read_root() -> dict:
    return {
        "message": "Привет, студент!",
        "title": app.title,
        "description": app.description,
        "version": app.version,
        "contact": app.contact,
    }


@app.get("/tasks", tags=["Задачи"], summary="Все задачи")
async def get_all_tasks() -> dict:
    return {"count": len(tasks_db), "tasks": tasks_db}


@app.get("/tasks/quadrant/{quadrant}", tags=["Задачи"])
async def get_tasks_by_quadrant(quadrant: str) -> dict:
    if quadrant not in QUADRANTS:
        raise HTTPException(
            status_code=400,
            detail="Неверный квадрант. Используйте: Q1, Q2, Q3, Q4",
        )

    filtered_tasks = [
        task for task in tasks_db if task["quadrant"] == quadrant
    ]
    return {
        "quadrant": quadrant,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks,
    }


# Конкретные маршруты обязательно объявляем до /tasks/{task_id}.
@app.get("/tasks/stats", tags=["Статистика"], summary="Статистика задач")
async def get_tasks_stats() -> dict:
    by_quadrant = {quadrant: 0 for quadrant in QUADRANTS}
    by_status = {status: 0 for status in STATUSES}

    # Один проход по всем задачам, независимо от размера списка.
    for task in tasks_db:
        by_quadrant[task["quadrant"]] += 1
        by_status["completed" if task["completed"] else "pending"] += 1

    return {
        "total_tasks": len(tasks_db),
        "by_quadrant": by_quadrant,
        "by_status": by_status,
    }


@app.get("/tasks/status/{status}", tags=["Задачи"])
async def get_tasks_by_status(status: str) -> dict:
    if status not in STATUSES:
        raise HTTPException(
            status_code=404,
            detail="Статус не найден. Используйте: completed, pending",
        )

    filtered_tasks = [task for task in tasks_db if task["completed"] == (status == "completed")]
    if not filtered_tasks:
        raise HTTPException(
            status_code=404, detail="Задачи с указанным статусом не найдены"
        )

    return {
        "status": status,
        "count": len(filtered_tasks),
        "tasks": filtered_tasks,
    }


@app.get("/tasks/search", tags=["Задачи"], summary="Поиск по ключевому слову")
async def search_tasks(q: str) -> dict:
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(
            status_code=422, detail="Введите минимум 2 символа для поиска"
        )

    # casefold учитывает регистр, в том числе при поиске по-русски.
    keyword = query.casefold()
    filtered_tasks = [
        task for task in tasks_db
        if keyword in task["title"].casefold()
        or keyword in (task["description"] or "").casefold()
    ]

    if not filtered_tasks:
        raise HTTPException(status_code=404, detail="Задачи не найдены")

    return {"query": query, "count": len(filtered_tasks), "tasks": filtered_tasks}


# Динамический маршрут объявляется последним.
@app.get("/tasks/{task_id}", tags=["Задачи"], summary="Задача по ID")
async def get_task_by_id(task_id: int) -> dict:
    for task in tasks_db:
        if task["id"] == task_id:
            return task

    raise HTTPException(status_code=404, detail="Задача не найдена")
