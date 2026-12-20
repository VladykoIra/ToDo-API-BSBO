# ToDo API — Матрица Эйзенхауэра

Учебное REST API на FastAPI для просмотра задач, фильтрации, поиска и статистики.
Автор: Латыпов Владислав Витальевич, студент 4 курса ИТ.

## Технологии

- Python 3.11
- FastAPI
- Uvicorn
- Pydantic
- Git / GitHub
- Тестирование: unittest, FastAPI TestClient

## Матрица Эйзенхауэра

| Квадрант | Значение |
|---|---|
| Q1 | Важно и срочно |
| Q2 | Важно, не срочно |
| Q3 | Не важно, срочно |
| Q4 | Не важно, не срочно |

На первом этапе данные хранятся в списке tasks_db в main.py;
постоянная база данных будет подключена на последующих этапах.

## Запуск (PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

API: http://127.0.0.1:8000
Swagger UI: http://127.0.0.1:8000/docs
ReDoc: http://127.0.0.1:8000/redoc

## Endpoints

| Метод | URL | Описание |
|---|---|---|
| GET | / | Информация о приложении |
| GET | /tasks | Все задачи |
| GET | /tasks/quadrant/Q1 | Задачи квадранта |
| GET | /tasks/stats | Статистика |
| GET | /tasks/status/completed | Выполненные задачи |
| GET | /tasks/search?q=проект | Поиск в title и description |
| GET | /tasks/1 | Задача по ID |

Пример ответа GET /tasks/stats для четырёх тестовых записей:

```json
{
  "total_tasks": 4,
  "by_quadrant": {"Q1": 1, "Q2": 1, "Q3": 1, "Q4": 1},
  "by_status": {"completed": 1, "pending": 3}
}
```

Статистика вычисляется одним проходом по списку; пустые группы сохраняются с нулём.
Поиск нечувствителен к регистру; минимум два символа после удаления пробелов.
Некорректный квадрант: 400; отсутствующая задача, статус
или совпадение поиска: 404; короткий или отсутствующий q/нецелое ID: 422.

## Тестирование

```powershell
python -m unittest -v
```

