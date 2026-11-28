import os
import sqlite3
import socket
import time
from fastapi import FastAPI, Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI(title="DevOps Task App", version="1.0.0")

# Setup templates and static assets
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

START_TIME = time.time()
DB_FILE = os.getenv("DB_FILE", "tasks.db")

def init_db():          
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            completed BOOLEAN NOT NULL DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()

init_db()

# --- DevOps & SRE Health Probes ---

@app.get("/healthz", status_code=status.HTTP_200_OK)
def liveness():
    """Liveness probe: verifies process is alive."""
    return {"status": "healthy"}

@app.get("/ready")
def readiness():
    """Readiness probe: validates DB connection before serving traffic."""
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.execute("SELECT 1")
        conn.close()
        return {"ready": True, "uptime": round(time.time() - START_TIME, 2)}
    except Exception as e:
        return {"ready": False, "error": str(e)}, status.HTTP_503_SERVICE_UNAVAILABLE

# --- Web UI Routes ---

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, completed FROM tasks ORDER BY id DESC")
    tasks = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "tasks": tasks,
            "hostname": socket.gethostname(),
            "environment": os.getenv("APP_ENV", "local"),
        },
    )

@app.post("/tasks/add")
def add_task(title: str = Form(...)):
    if title.strip():
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO tasks (title) VALUES (?)", (title.strip(),))
        conn.commit()
        conn.close()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)

@app.post("/tasks/delete/{task_id}")
def delete_task(task_id: int):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    conn.close()
    return RedirectResponse(url="/", status_code=status.HTTP_303_SEE_OTHER)