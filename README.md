<<<<<<< HEAD
# Customer Support Ticket Management System

A learning-focused full-stack application using Streamlit, FastAPI, Pydantic, SQLAlchemy and SQLite. Streamlit communicates with FastAPI over HTTP; only the backend accesses the database.

## Architecture

`Browser -> Streamlit (8501) -> REST/JSON -> FastAPI (8000) -> SQLAlchemy -> SQLite`

## Project structure

```text
customer-support-manager/
├── backend/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── model.py
│   └── schemas.py
├── frontend/
│   └── app.py
├── tests/
│   └── test_api.py
├── requirements.txt
├── .gitignore
└── README.md
```

The SQLite file is created automatically at `backend/tickets.db` when the API starts. `DATABASE_URL` can override the database location. Tests use a separate in-memory SQLite database and do not delete development records.

## Windows PowerShell setup

Run from the project root:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use this for the current terminal only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

## Run the backend

Open Terminal 1 at the project root, activate the environment, then run:

```powershell
python -m uvicorn backend.main:app --reload
```

Open Swagger UI at http://127.0.0.1:8000/docs. Health check: http://127.0.0.1:8000/health.

## Run the frontend

Open Terminal 2 at the project root, activate the same environment, then run:

```powershell
python -m streamlit run frontend/app.py
```

The frontend defaults to `http://127.0.0.1:8000`. To change it:

```powershell
$env:API_BASE_URL = "http://127.0.0.1:8000"
```

## Run tests

From the project root:

```powershell
python -m pytest -v
```

Tests override the FastAPI database dependency with an isolated in-memory database. They do not use or erase `backend/tickets.db`.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Welcome message |
| GET | `/health` | Health status |
| POST | `/tickets` | Create a ticket (201) |
| GET | `/tickets` | List tickets; optional `search`, `priority`, `status` filters |
| GET | `/tickets/stats/summary` | Dashboard counts |
| GET | `/tickets/{ticket_id}` | Get one ticket (404 if missing) |
| PUT | `/tickets/{ticket_id}` | Partially update supplied fields (404 if missing) |
| DELETE | `/tickets/{ticket_id}` | Delete a ticket (404 if missing) |

## Learning notes

- **REST:** Streamlit sends HTTP requests and JSON data to FastAPI.
- **Pydantic:** Validates incoming request bodies and allowed priority/status values.
- **SQLAlchemy ORM:** Maps Python `Ticket` objects to rows in the `tickets` table.
- **Session dependency:** `get_db()` yields a request-scoped session and closes it afterward.
- **Transactions:** Successful writes commit; database failures roll back.
- **Persistence:** SQLite stores records in a local file, so records survive application restarts.

## Production considerations

This is a local learning/portfolio application, not a production-hardened service. Before production use, add authentication and authorization, CSRF/security considerations for deployment, database migrations (for example Alembic), structured logging, pagination, rate limiting, backups, secrets management, stronger integration/UI tests and deployment-specific configuration. SQLite is suitable for a small local application; a concurrent multi-user production workload may call for PostgreSQL.
=======
# customer-support-manager
Support Ticket Management System using FastAPI, Streamlit and SQLite
>>>>>>> 49743aee518aaeb0f815f8d61d03d64d5b0cade8
