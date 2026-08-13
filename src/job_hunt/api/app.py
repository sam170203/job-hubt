from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from job_hunt.api.routes import applications, feedback, followups, jobs, resumes, skills
from job_hunt.db import init_db

app = FastAPI(title="JobOS API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()  # creates tracker_states table if missing


app.include_router(jobs.router)
app.include_router(applications.router)
app.include_router(followups.router)
app.include_router(feedback.router)
app.include_router(resumes.router)
app.include_router(skills.router)
