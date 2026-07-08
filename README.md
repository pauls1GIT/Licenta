# Language Learning App — Setup and Run Guide

This project is a full-stack language learning application with:

- **Backend:** FastAPI, SQLAlchemy, Alembic, OpenAI API
- **Frontend:** React, Vite, TypeScript, TailwindCSS
- **Database:** SQLite by default, with optional Microsoft SQL Server support

---

## 1. Required software

Install these before running the project.

### Backend requirements

- **Python 3.11 or newer**
  - Python 3.14 works as well.
  - On Windows, verify with:

```bat
py -3.14 --version
```

- **pip**
  - Usually included with Python.

- **Git**
  - Optional, but useful if you clone the project from a repository.

### Frontend requirements

- **Node.js 20.19+ or Node.js 22.12+**
  - Required by the Vite version used in this project.
  - Check with:

```bat
node --version
npm --version
```

### Optional database requirement

The app uses **SQLite by default**, so you do not need to install SQL Server just to run it locally.

Install Microsoft SQL Server only if you want to use MSSQL instead of SQLite:

- SQL Server Express or full SQL Server
- SQL Server Management Studio, optional but useful
- Microsoft **ODBC Driver 17 for SQL Server** or compatible newer driver

---

## 2. Project structure

Expected structure:

```text
project-root/
│
├── app/                  # FastAPI backend
├── migrations/           # Alembic database migrations
├── scripts/              # Helper scripts, including seed.py and migrate.py
├── ui/                   # React/Vite frontend
├── requirements.txt      # Backend Python dependencies
├── pyproject.toml        # Python project metadata
├── alembic.ini           # Alembic configuration
├── .env.example          # Example backend environment variables
└── README.md
```

Always run backend commands from the **project root**, not from inside `app/`.

---

## 3. Backend setup

### Step 1 — Open terminal in the project root

Example:

```bat
cd D:\Python\Licenta_v53
```

### Step 2 — Create a virtual environment

For Python 3.14:

```bat
py -3.14 -m venv .venv
```

Activate it:

```bat
.venv\Scripts\activate
```

After activation, your terminal should show `(.venv)`.

### Step 3 — Install backend dependencies

```bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

This installs packages such as:

- `fastapi`
- `uvicorn`
- `sqlalchemy`
- `alembic`
- `pyodbc`
- `python-dotenv`
- `python-jose`
- `passlib`
- `openai`
- `pydantic`
- `python-multipart`

---

## 4. Backend environment variables

Create a `.env` file in the project root.

You can copy the example file:

```bat
copy .env.example .env
```

Example `.env` for local SQLite development:

```env
OPENAI_API_KEY=your_openai_api_key_here
JWT_SECRET=change_this_to_a_random_secret
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

DB_TYPE=sqlite
SQLITE_PATH=./duolingo.db
```

Notes:

- `OPENAI_API_KEY` is needed for AI-powered features.
- `JWT_SECRET` is used for login tokens.
- `DB_TYPE=sqlite` is easiest for local development.
- The SQLite database file will be created automatically as `duolingo.db`.

---

## 5. Optional MSSQL configuration

Use this only if you want SQL Server instead of SQLite.

Update `.env` like this:

```env
OPENAI_API_KEY=your_openai_api_key_here
JWT_SECRET=change_this_to_a_random_secret
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

DB_TYPE=mssql
SQL_SERVER=localhost\SQLEXPRESS
SQL_DATABASE=DuolingoClone2
SQL_DRIVER=ODBC Driver 17 for SQL Server
SQL_TRUSTED=yes
```

Before running the app with MSSQL, make sure:

- SQL Server is running.
- The database exists, for example `DuolingoClone2`.
- The ODBC Driver listed in `SQL_DRIVER` is installed.
- Windows Authentication is allowed if `SQL_TRUSTED=yes`.

---

## 6. Run database migrations

The app runs Alembic migrations automatically on startup.

You can also run them manually from the project root:

```bat
python scripts\migrate.py upgrade head
```

---

## 7. Optional seed data

To create demo users and sample learning data:

```bat
python scripts\seed.py
```

Demo users created by the seed script:

```text
username: alice
username: bob
username: charlie
password: password
```

---

## 8. Run the backend

From the project root, with the virtual environment activated:

```bat
python -m uvicorn app.main:app --reload
```

Or force Python 3.14 explicitly:

```bat
py -3.14 -m uvicorn app.main:app --reload
```

The backend should run at:

```text
http://localhost:8000
```

Open the API docs at:

```text
http://localhost:8000/docs
```

Open the OpenAPI JSON at:

```text
http://localhost:8000/openapi.json
```

---

## 9. Frontend setup

Open a second terminal.

Go to the frontend folder:

```bat
cd D:\Python\Licenta_v53\ui
```

Install frontend dependencies:

```bat
npm install
```

This installs React, Vite, TypeScript, Zustand, TailwindCSS, React Flow, and other frontend packages from `package.json`.

---

## 10. Run the frontend

From the `ui/` folder:

```bat
npm run dev
```

The frontend should run at:

```text
http://localhost:5173
```

The Vite config proxies `/api` requests to:

```text
http://localhost:8000
```

So you should run both servers at the same time:

```text
Backend:  http://localhost:8000
Frontend: http://localhost:5173
```

---

## 11. Normal development startup order

Recommended startup order:

```bat
cd D:\Python\Licenta_v53
.venv\Scripts\activate
python -m uvicorn app.main:app --reload
```

Then in a second terminal:

```bat
cd D:\Python\Licenta_v53\ui
npm run dev
```

Then open:

```text
http://localhost:5173
```

---

## 12. Common issues

### Python imports do not work

Make sure you started the backend from the project root:

```bat
cd D:\Python\Licenta_v53
python -m uvicorn app.main:app --reload
```

Do not start it from inside `app/`.

### Wrong Python version

Check the interpreter:

```bat
python --version
where python
```

To force Python 3.14:

```bat
py -3.14 -m uvicorn app.main:app --reload
```

### Frontend cannot reach backend

Make sure the backend is running on:

```text
http://localhost:8000
```

The frontend proxy in `ui/vite.config.ts` forwards `/api` requests to that address.

### MSSQL connection fails

Check that:

- SQL Server is running.
- The database exists.
- The ODBC driver name matches the installed driver.
- Your `.env` uses the correct server name.

For local testing, switch back to SQLite:

```env
DB_TYPE=sqlite
SQLITE_PATH=./duolingo.db
```

### WebSocket closes immediately

Run the backend from the project root and make sure the controller imports are correct. If you see an error such as:

```text
AttributeError: 'GameRoom' object has no attribute 'broadcast'
```

then the controller should call the room messenger/runtime broadcast method instead of `room.broadcast(...)`.

---

## 13. Useful commands

Backend:

```bat
python -m uvicorn app.main:app --reload
python scripts\migrate.py upgrade head
python scripts\seed.py
```

Frontend:

```bat
npm install
npm run dev
npm run build
npm run preview
```

