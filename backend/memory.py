import sqlite3
import json
from datetime import datetime
from typing import List, Dict, Any

DB_PATH = "agent_memory.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            due_date TEXT,
            created_at TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            activity_log TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def save_memory(category: str, content: str) -> str:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO memories (category, content, created_at) VALUES (?, ?, ?)",
        (category, content, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()
    return f"Saved to long-term memory under [{category}]: {content}"

def get_all_memories() -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    rows = c.execute("SELECT * FROM memories ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_memory(memory_id: int) -> bool:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    deleted = c.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

def manage_task(action: str, title: str = "", task_id: int = 0, status: str = "completed", due_date: str = "") -> str:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    if action == "add":
        c.execute(
            "INSERT INTO tasks (title, status, due_date, created_at) VALUES (?, 'pending', ?, ?)",
            (title, due_date, datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()
        return f"Task added: '{title}' (Due: {due_date or 'No deadline'})"
    elif action == "list":
        rows = c.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
        conn.close()
        if not rows:
            return "No tasks currently tracked."
        return json.dumps([dict(r) for r in rows])
    elif action == "update":
        c.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        conn.commit()
        conn.close()
        return f"Task #{task_id} updated to '{status}'."
    conn.close()
    return "Invalid task action."

def save_chat_message(session_id: str, role: str, content: str, activity_log: list = None):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        "INSERT INTO messages (session_id, role, content, activity_log, created_at) VALUES (?, ?, ?, ?, ?)",
        (session_id, role, content, json.dumps(activity_log or []), datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

def get_chat_history(session_id: str) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    rows = c.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        item = dict(r)
        item["activity_log"] = json.loads(item["activity_log"]) if item["activity_log"] else []
        result.append(item)
    return result

def get_sessions() -> List[str]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    rows = c.execute("SELECT DISTINCT session_id FROM messages ORDER BY id DESC").fetchall()
    conn.close()
    return [r[0] for r in rows]

init_db()
