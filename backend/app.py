import os
import pymysql
from flask import Flask, g, jsonify, request

app = Flask(__name__)

# 是否已初始化数据库表（惰性建表，避免 MySQL 未就绪时崩溃）
_table_ready = False


def get_db():
    """每个请求按需建立数据库连接（避免启动时 MySQL 未就绪导致崩溃）。"""
    if "db" not in g:
        g.db = pymysql.connect(
            host=os.environ.get("DB_HOST", "localhost"),
            port=int(os.environ.get("DB_PORT", "3306")),
            user=os.environ.get("DB_USER", "todo"),
            password=os.environ.get("DB_PASSWORD", "todo123"),
            database=os.environ.get("DB_NAME", "todo"),
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def ensure_table(conn):
    """首次访问时创建 todos 表。"""
    global _table_ready
    if _table_ready:
        return
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS todos (
                id INT AUTO_INCREMENT PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                done TINYINT(1) NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    conn.commit()
    _table_ready = True


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.get("/api/todos")
def list_todos():
    conn = get_db()
    ensure_table(conn)
    with conn.cursor() as cur:
        cur.execute("SELECT id, title, done FROM todos ORDER BY id DESC")
        rows = cur.fetchall()
    return jsonify(
        [{"id": r["id"], "title": r["title"], "done": bool(r["done"])} for r in rows]
    )


@app.post("/api/todos")
def create_todo():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    if not title:
        return jsonify(error="title is required"), 400
    conn = get_db()
    ensure_table(conn)
    with conn.cursor() as cur:
        cur.execute("INSERT INTO todos (title) VALUES (%s)", (title,))
        new_id = cur.lastrowid
    conn.commit()
    return jsonify(id=new_id, title=title, done=False), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
