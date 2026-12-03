from flask import Flask, jsonify, request, send_from_directory
import sqlite3
from pathlib import Path

app = Flask(__name__)
DB = Path(__file__).with_name("notes.db")

def db():
    connection = sqlite3.connect(DB)
    connection.row_factory = sqlite3.Row
    return connection

def setup():
    with db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP)")

@app.get("/")
def home():
    return send_from_directory("static", "index.html")

@app.get("/api/notes")
def notes():
    with db() as con:
        rows = con.execute("SELECT * FROM notes ORDER BY updated_at DESC, id DESC").fetchall()
    return jsonify([dict(row) for row in rows])

@app.post("/api/notes")
def create():
    data = request.get_json(silent=True) or {}
    title, content = str(data.get("title", "")).strip(), str(data.get("content", "")).strip()
    if not title or not content:
        return jsonify(error="Enter both a title and note content."), 400
    with db() as con:
        cur = con.execute("INSERT INTO notes(title, content) VALUES(?, ?)", (title[:100], content))
        row = con.execute("SELECT * FROM notes WHERE id=?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201

@app.put("/api/notes/<int:note_id>")
def update(note_id):
    data = request.get_json(silent=True) or {}
    title, content = str(data.get("title", "")).strip(), str(data.get("content", "")).strip()
    if not title or not content:
        return jsonify(error="Enter both a title and note content."), 400
    with db() as con:
        cur = con.execute("UPDATE notes SET title=?, content=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (title[:100], content, note_id))
        if not cur.rowcount:
            return jsonify(error="Note not found."), 404
        row = con.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
    return jsonify(dict(row))

@app.delete("/api/notes/<int:note_id>")
def delete(note_id):
    with db() as con:
        cur = con.execute("DELETE FROM notes WHERE id=?", (note_id,))
    return (jsonify(message="Deleted"), 200) if cur.rowcount else (jsonify(error="Note not found."), 404)

if __name__ == "__main__":
    setup()
    app.run(debug=True)
