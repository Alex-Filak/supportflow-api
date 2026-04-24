from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.database import Base, engine, ensure_sqlite_schema
from app.routers import assignment, auth, categories, comments, skills, tickets, users


Base.metadata.create_all(bind=engine)
ensure_sqlite_schema()

app = FastAPI(title="SupportFlow API", version="1.0.0")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(tickets.router)
app.include_router(comments.router)
app.include_router(skills.router)
app.include_router(assignment.router)

app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.get("/")
def ui():
    return FileResponse("app/static/index.html")


@app.get("/health")
def health():
    return {"status": "ok"}
