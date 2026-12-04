import sqlite3
from contextvars import ContextVar
SESSION_DB = ContextVar("session_db", default=None)
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "actionpilot.db"

def connect():
    conn = sqlite3.connect(SESSION_DB.get() or DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            priority TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'open',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")

def log(action, details):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as c:
        c.execute("INSERT INTO activity(action,details,created_at) VALUES(?,?,?)", (action, str(details)[:500], now))

def create_task(title, description="", priority="medium"):
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as c:
        cur = c.execute("INSERT INTO tasks(title,description,priority,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                        (title, description, priority, "open", now, now))
        task_id = cur.lastrowid
    log("create_task", f"Created task #{task_id}: {title}")
    return task_id

def get_tasks():
    with connect() as c:
        rows = c.execute("SELECT * FROM tasks ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, id DESC").fetchall()
    return [dict(r) for r in rows]

def get_task(task_id):
    with connect() as c:
        row = c.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    return dict(row) if row else None

def update_task(task_id, title=None, description=None, priority=None, status=None):
    task = get_task(task_id)
    if not task:
        return False
    values = {
        "title": title if title is not None else task["title"],
        "description": description if description is not None else task["description"],
        "priority": priority if priority is not None else task["priority"],
        "status": status if status is not None else task["status"],
    }
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connect() as c:
        c.execute("UPDATE tasks SET title=?,description=?,priority=?,status=?,updated_at=? WHERE id=?",
                  (values["title"], values["description"], values["priority"], values["status"], now, task_id))
    log("update_task", f"Updated task #{task_id}")
    return True

def delete_task(task_id):
    task = get_task(task_id)
    if not task:
        return False
    with connect() as c:
        c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    log("delete_task", f"Deleted task #{task_id}: {task['title']}")
    return True

def get_recent_activity(limit=10):
    with connect() as c:
        rows = c.execute("SELECT * FROM activity ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]
