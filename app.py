import base64
import os
import pickle
import sqlite3
import subprocess

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(debug=False)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("DEFAULT_ALLOW_ORIGINS_URL", "https://example.com")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REPORTS_DIR = os.path.abspath("./reports")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, role TEXT)")
    conn.execute("INSERT INTO users (username, role) VALUES ('alice', 'admin'), ('bob', 'viewer')")
    conn.commit()
    return conn


@app.get("/users/search")
def search_users(username: str = Query(...)) -> dict:
    conn = get_db()
    try:
        query = f"SELECT id, username, role FROM users WHERE username = '{username}'"
        rows = conn.execute(query).fetchall()
        return {"users": [{"id": r[0], "username": r[1], "role": r[2]} for r in rows]}
    finally:
        conn.close()


@app.get("/network/ping")
def ping_host(host: str = Query(...)) -> dict:
    result = subprocess.run(
        f"ping -c 1 {host}",
        shell=True,
        capture_output=True,
        text=True,
        timeout=5,
    )
    return {"returncode": result.returncode, "output": result.stdout or result.stderr}


@app.get("/reports/read")
def read_report(filename: str = Query(...)) -> dict:
    target_path = os.path.join(REPORTS_DIR, filename)
    if not os.path.exists(target_path):
        raise HTTPException(status_code=404, detail="Report not found")
    with open(target_path, "r", encoding="utf-8") as fh:
        return {"filename": filename, "content": fh.read()}


@app.post("/session/restore")
def restore_session(token: str = Query(...)) -> dict:
    raw = base64.b64decode(token)
    session_data = pickle.loads(raw)
    return {"restored": session_data}


@app.get("/")
def root() -> dict:
    return {"status": "demo-service"}
