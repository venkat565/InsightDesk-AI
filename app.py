"""IntelliCore AI – Enterprise Knowledge and Decision Assistant."""

import os

# Keep LangChain tracing off, including when enabled by the developer's shell.
os.environ.update(LANGCHAIN_TRACING_V2="false", LANGSMITH_TRACING="false")
import hashlib, json, secrets, sqlite3, threading, time, webbrowser
from contextlib import contextmanager
from pathlib import Path
from fastapi import FastAPI, Request, Response, UploadFile, Depends, HTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from typing import Literal
import uvicorn
import analytics, reasoning, reports, evaluate
from sample_data import ROOT, SALES, NOTES

BASE = Path(__file__).resolve().parent
DB = BASE / "data" / "local.sqlite"
app = FastAPI(title="IntelliCore AI – Enterprise Knowledge and Decision Assistant")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
app.mount("/assets", StaticFiles(directory=BASE / "web" / "dist"), name="assets")


@contextmanager
def db():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        with c:
            yield c
    finally:
        c.close()


def init():
    DB.parent.mkdir(exist_ok=True)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS accounts(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE,salt BLOB,secret BLOB);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER,expires INTEGER);
        CREATE TABLE IF NOT EXISTS files(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,name TEXT COLLATE NOCASE,kind TEXT,info TEXT,payload TEXT,UNIQUE(uid,name));
        CREATE TABLE IF NOT EXISTS answers(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP,report TEXT);
        """)


init()


@app.middleware("http")
async def boundary(request: Request, call_next):
    if request.method not in ("GET", "HEAD"):
        if (
            request.headers.get("x-intellicore") != "local"
            or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
        ):
            return JSONResponse(
                {"detail": "Open the local dashboard to make changes."}, 403
            )
        if int(request.headers.get("content-length") or 0) > 11_000_000:
            return JSONResponse({"detail": "Use files up to 10 MB."}, 413)
    r = await call_next(request)
    r.headers["Cache-Control"] = "no-store"
    r.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"
    )
    r.headers["X-Content-Type-Options"] = "nosniff"
    return r


@app.exception_handler(ValueError)
async def invalid(request, exc):
    return JSONResponse({"detail": str(exc)[:350]}, 422)


@app.get("/")
def index():
    return FileResponse(BASE / "web/index.html")


class Login(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9_-]{3,32}$")
    password: str = Field(min_length=8, max_length=128)
    create: bool = False


def token(request):
    return hashlib.sha256(request.cookies.get("ic_session", "").encode()).hexdigest()


def user(request: Request):
    with db() as c:
        row = c.execute(
            "SELECT uid FROM sessions WHERE token=? AND expires>?",
            (token(request), time.time()),
        ).fetchone()
    if row is None:
        raise HTTPException(401, "Please sign in again.")
    return row["uid"]


def key(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600000)


@app.post("/api/session")
def signin(login: Login, response: Response):
    with db() as c:
        if login.create:
            salt = secrets.token_bytes(16)
            try:
                uid = c.execute(
                    "INSERT INTO accounts(name,salt,secret) VALUES(?,?,?)",
                    (login.name, salt, key(login.password, salt)),
                ).lastrowid
            except sqlite3.IntegrityError:
                raise HTTPException(
                    409, "That username already exists. Choose Sign in."
                )
        else:
            row = c.execute(
                "SELECT * FROM accounts WHERE name=?", (login.name,)
            ).fetchone()
            if not row or not secrets.compare_digest(
                row["secret"], key(login.password, row["salt"])
            ):
                raise HTTPException(400, "Check your local username and password.")
            uid = row["id"]
        raw = secrets.token_hex(32)
        c.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
        c.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (hashlib.sha256(raw.encode()).hexdigest(), uid, time.time() + 43200),
        )
    response.set_cookie(
        "ic_session", raw, httponly=True, samesite="strict", max_age=43200, path="/api"
    )
    return {"name": login.name}


@app.delete("/api/session")
def logout(request: Request, response: Response):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token=?", (token(request),))
    response.delete_cookie("ic_session", path="/api")
    return {}


@app.get("/api/initial")
def initial(request: Request):
    try:
        uid = user(request)
    except HTTPException:
        return None
    return state(uid)


@app.get("/api/state")
def state(uid: int = Depends(user)):
    with db() as c:
        name = c.execute("SELECT name FROM accounts WHERE id=?", (uid,)).fetchone()[0]
        files = [
            dict(id=r["id"], name=r["name"], kind=r["kind"], **json.loads(r["info"]))
            for r in c.execute(
                "SELECT id,name,kind,info FROM files WHERE uid=? ORDER BY id DESC",
                (uid,),
            )
        ]
        history = [
            dict(id=r["id"], created=r["created"], **json.loads(r["report"]))
            for r in c.execute(
                "SELECT * FROM answers WHERE uid=? ORDER BY id DESC LIMIT 50", (uid,)
            )
        ]
    return dict(name=name, files=files, history=history, models=reasoning.models())


def prepare(name, raw):
    ext = Path(name).suffix.lower()
    if (
        not raw
        or len(raw) > 10_000_000
        or ext not in [".csv", ".xlsx", ".pdf"]
        or len(name) > 125
    ):
        raise ValueError(
            "Use a PDF, CSV or XLSX file of up to 10 MB with a short filename."
        )
    try:
        if ext == ".pdf":
            payload = reasoning.document(raw)
            info = dict(
                pages=payload["pages"],
                embedded=payload["embedded"],
                count=len(payload["chunks"]),
            )
            kind = "pdf"
        else:
            payload = analytics.parse_table(name, raw)
            info = dict(
                columns=payload["columns"],
                measures=payload["measures"],
                count=len(payload["rows"]),
                preview=payload["rows"][:5],
            )
            kind = "table"
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(
            "Could not read the file. Check the format and remove password protection."
        ) from exc
    return name, kind, json.dumps(info), json.dumps(payload)


def insert(uid, items):
    with db() as c:
        if (
            c.execute("SELECT COUNT(*) FROM files WHERE uid=?", (uid,)).fetchone()[0]
            + len(items)
            > 15
        ):
            raise ValueError(
                "Limit of 15 files per account. Remove another file first."
            )
        try:
            c.executemany(
                "INSERT INTO files(uid,name,kind,info,payload) VALUES (?,?,?,?,?)",
                [(uid, *item) for item in items],
            )
        except sqlite3.IntegrityError:
            raise HTTPException(
                409,
                "Filename already exists. Rename the new file or remove the existing one first.",
            )
    return {"added": len(items)}


@app.post("/api/files")
def upload(file: UploadFile, uid: int = Depends(user)):
    name = Path((file.filename or "").replace(chr(92), "/")).name
    return insert(uid, [prepare(name, file.file.read(10_000_001))])


@app.post("/api/demo")
def demo(uid: int = Depends(user)):
    with db() as c:
        existing = {
            r[0].lower()
            for r in c.execute("SELECT name FROM files WHERE uid=?", (uid,))
        }
    items = [
        prepare(n, (ROOT / n).read_bytes())
        for n in (SALES, NOTES)
        if n.lower() not in existing
    ]
    return insert(uid, items)


@app.delete("/api/files/{fid}")
def remove(fid: int, uid: int = Depends(user)):
    with db() as c:
        c.execute("DELETE FROM files WHERE id=? AND uid=?", (fid, uid))
    return {}


def source(uid, fid, kind):
    with db() as c:
        r = c.execute(
            "SELECT name,payload FROM files WHERE id=? AND uid=? AND kind=?",
            (fid, uid, kind),
        ).fetchone()
    if not r:
        raise HTTPException(404, "Select a file in this workspace.")
    return dict(name=r[0], payload=json.loads(r[1]))


class Selection(BaseModel):
    op: Literal["COUNT", "SUM", "MIN", "MAX", "AVG"]
    measure: str | None
    group: str | None


class Query(BaseModel):
    selection: Selection | None = None
    question: str = Field(min_length=2, max_length=500)
    mode: Literal["auto", "data", "docs", "both"] = "auto"
    table: int | None = None
    pdf: int | None = None
    ai: bool = True


@app.post("/api/ask")
def ask(q: Query, uid: int = Depends(user)):
    table = source(uid, q.table, "table") if q.table and q.mode != "docs" else None
    docs = []
    if q.mode != "data":
        with db() as c:
            ids = [
                r[0]
                for r in c.execute(
                    "SELECT id FROM files WHERE uid=? AND kind='pdf'", (uid,)
                )
            ]
        docs = [source(uid, fid, "pdf") for fid in ([q.pdf] if q.pdf else ids)]
    report = reasoning.ask(
        question=q.question,
        mode=q.mode,
        table=table,
        docs=docs,
        ai=q.ai,
        selection=(
            dict(**q.selection.model_dump(), filters=[])
            if q.selection and q.mode == "data"
            else None
        ),
    )
    with db() as c:
        aid = c.execute(
            "INSERT INTO answers(uid,report) VALUES(?,?)", (uid, json.dumps(report))
        ).lastrowid
        c.execute(
            "DELETE FROM answers WHERE uid=? AND id NOT IN (SELECT id FROM answers WHERE uid=? ORDER BY id DESC LIMIT 50)",
            (uid, uid),
        )
    return {"id": aid}


@app.get("/api/chart/{fid}")
def chart(
    fid: int, measure: str, group: str = "", op: str = "SUM", uid: int = Depends(user)
):
    t = source(uid, fid, "table")
    return analytics.run(
        t["payload"],
        dict(measure=measure or None, group=group or None, op=op, filters=[]),
    )


@app.delete("/api/history/{aid}")
def forget(aid: int, uid: int = Depends(user)):
    with db() as c:
        c.execute("DELETE FROM answers WHERE uid=? AND id=?", (uid, aid))
    return {}


@app.get("/api/reports/{aid}")
def report(aid: int, uid: int = Depends(user)):
    with db() as c:
        r = c.execute(
            "SELECT * FROM answers WHERE uid=? AND id=?", (uid, aid)
        ).fetchone()
    if not r:
        raise HTTPException(404, "Report unavailable.")
    output = reports.pdf(dict(created=r["created"], **json.loads(r["report"])))
    return Response(
        output,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="IntelliCore-AI-{aid}.pdf"'
        },
    )


@app.post("/api/evaluate")
def check(uid: int = Depends(user)):
    return evaluate.benchmark()


if __name__ == "__main__":
    threading.Timer(2, lambda: webbrowser.open("http://127.0.0.1:8770")).start()
    uvicorn.run(app, host="127.0.0.1", port=8770)
