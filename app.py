from flask import Flask, jsonify, request, send_from_directory
import sqlite3
from pathlib import Path

app = Flask(__name__)
DB = Path(__file__).with_name("team.db")
SEED = [
    ("Ava Patel","Product Designer","Designing clear and friendly experiences","AP","available"),
    ("Noah Kim","Frontend Developer","Building the interface and interactions","NK","available"),
    ("Mia Chen","Backend Developer","Keeping services reliable and fast","MC","busy"),
    ("Ethan Roy","QA Engineer","Making every release feel ready","ER","away"),
    ("Zoe Martin","Project Coordinator","Helping the team stay in sync","ZM","available"),
    ("Liam Das","Data Analyst","Turning information into useful insights","LD","busy")
]

def db():
    c=sqlite3.connect(DB)
    c.row_factory=sqlite3.Row
    return c

def setup():
    with db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,role TEXT NOT NULL,bio TEXT NOT NULL,initials TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('available','busy','away')),updated_at TEXT DEFAULT CURRENT_TIMESTAMP)")
        if c.execute("SELECT COUNT(*) FROM members").fetchone()[0]==0:
            c.executemany("INSERT INTO members(name,role,bio,initials,status) VALUES(?,?,?,?,?)",SEED)

@app.get("/")
def home():
    return send_from_directory("static","index.html")

@app.get("/api/members")
def members():
    with db() as c:
        rows=c.execute("SELECT * FROM members ORDER BY id").fetchall()
    return jsonify([dict(x) for x in rows])

@app.patch("/api/members/<int:member_id>")
def update(member_id):
    status=(request.get_json(silent=True) or {}).get("status")
    if status not in {"available","busy","away"}:
        return jsonify(error="Choose a valid status."),400
    with db() as c:
        cur=c.execute("UPDATE members SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?",(status,member_id))
        if not cur.rowcount:
            return jsonify(error="Team member not found."),404
        row=c.execute("SELECT * FROM members WHERE id=?",(member_id,)).fetchone()
    return jsonify(dict(row))

if __name__=="__main__":
    setup()
    app.run(debug=True)
