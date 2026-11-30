from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, g, jsonify, render_template, request

VALID_PRIORITIES = {"low", "medium", "high"}
VALID_STATUS_FILTERS = {"all", "active", "completed"}


def _validate_title(raw_title: Any) -> tuple[str | None, str | None]:
    """Validate and normalize a task title, returning (title, error_message)."""
    if not isinstance(raw_title, str) or not raw_title.strip():
        return None, "Task title is required."
    title = raw_title.strip()
    if len(title) > 200:
        return None, "Task title must be 200 characters or fewer."
    return title, None


def _validate_priority(raw_priority: Any) -> tuple[str | None, str | None]:
    """Validate and normalize a task priority, returning (priority, error_message)."""
    priority = str(raw_priority).lower()
    if priority not in VALID_PRIORITIES:
        return None, "Priority must be low, medium, or high."
    return priority, None


def _row_to_task(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite task row into a JSON-serializable dictionary."""
    return {
        "id": row["id"],
        "title": row["title"],
        "priority": row["priority"],
        "completed": bool(row["completed"]),
        "created_at": row["created_at"],
    }


def get_db(app: Flask) -> sqlite3.Connection:
    """Return a per-request SQLite connection bound to the app database."""
    if "db" not in g:
        conn = sqlite3.connect(app.config["DATABASE"])
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


def init_db(app: Flask) -> None:
    """Ensure the tasks table exists in the configured SQLite database."""
    db_path = Path(app.config["DATABASE"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium',
                completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()


def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    """Create and configure the Flask application instance."""
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=str(Path(__file__).with_name("tasks.db")),
    )
    if test_config:
        app.config.update(test_config)

    init_db(app)

    @app.teardown_appcontext
    def close_db(_exc: BaseException | None = None) -> None:
        conn = g.pop("db", None)
        if conn is not None:
            conn.close()

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    @app.get("/api/tasks")
    def list_tasks():
        status_filter = request.args.get("status", "all").lower()
        if status_filter not in VALID_STATUS_FILTERS:
            return jsonify({"error": "Invalid status filter."}), 400

        query = "SELECT id, title, priority, completed, created_at FROM tasks"
        params: tuple[Any, ...] = ()
        if status_filter == "active":
            query += " WHERE completed = 0"
        elif status_filter == "completed":
            query += " WHERE completed = 1"
        query += " ORDER BY completed ASC, id DESC"

        rows = get_db(app).execute(query, params).fetchall()
        return jsonify({"tasks": [_row_to_task(row) for row in rows]})

    @app.post("/api/tasks")
    def create_task():
        payload = request.get_json(silent=True) or {}
        title, title_error = _validate_title(payload.get("title"))
        if title_error:
            return jsonify({"error": title_error}), 400

        priority, priority_error = _validate_priority(payload.get("priority", "medium"))
        if priority_error:
            return jsonify({"error": priority_error}), 400

        conn = get_db(app)
        cursor = conn.execute(
            "INSERT INTO tasks (title, priority) VALUES (?, ?)",
            (title, priority),
        )
        conn.commit()
        row = conn.execute(
            "SELECT id, title, priority, completed, created_at FROM tasks WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
        return jsonify({"task": _row_to_task(row)}), 201

    @app.patch("/api/tasks/<int:task_id>")
    def update_task(task_id: int):
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or not payload:
            return jsonify({"error": "Update payload is required."}), 400

        conn = get_db(app)
        existing = conn.execute(
            "SELECT id, title, priority, completed, created_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        if existing is None:
            return jsonify({"error": "Task not found."}), 404

        updates: list[str] = []
        values: list[Any] = []

        if "title" in payload:
            title, title_error = _validate_title(payload["title"])
            if title_error:
                return jsonify({"error": title_error}), 400
            updates.append("title = ?")
            values.append(title)

        if "priority" in payload:
            priority, priority_error = _validate_priority(payload["priority"])
            if priority_error:
                return jsonify({"error": priority_error}), 400
            updates.append("priority = ?")
            values.append(priority)

        if "completed" in payload:
            if not isinstance(payload["completed"], bool):
                return jsonify({"error": "Completed must be a boolean."}), 400
            updates.append("completed = ?")
            values.append(1 if payload["completed"] else 0)

        if not updates:
            return jsonify({"error": "No valid fields to update."}), 400

        values.append(task_id)
        conn.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?", values)
        conn.commit()

        row = conn.execute(
            "SELECT id, title, priority, completed, created_at FROM tasks WHERE id = ?",
            (task_id,),
        ).fetchone()
        return jsonify({"task": _row_to_task(row)})

    @app.delete("/api/tasks/<int:task_id>")
    def delete_task(task_id: int):
        conn = get_db(app)
        cursor = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        conn.commit()
        if cursor.rowcount == 0:
            return jsonify({"error": "Task not found."}), 404
        return jsonify({"deleted": task_id})

    return app


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)
