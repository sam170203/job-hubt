"""Test only: start the real API on a throwaway database with a few jobs in it."""

import os
import shutil
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

data = Path(tempfile.gettempdir()) / "jobos-e2e"
shutil.rmtree(data, ignore_errors=True)
data.mkdir()
os.environ["JOB_HUNT_DATA_DIR"] = str(data)
os.environ.pop("JOBOS_AUTH_DISABLED", None)

import uvicorn  # noqa: E402

from job_hunt.auth.service import set_password  # noqa: E402
from job_hunt.clock import utcnow  # noqa: E402
from job_hunt.db import init_db, session_scope  # noqa: E402
from job_hunt.models import Job, Resume, TrackerState  # noqa: E402

init_db()
now = utcnow()
SKILLS = ["Python", "PyTorch"]
TEXT = "Python PyTorch " * 5
with session_scope() as s:
    set_password(s, os.environ["E2E_PASSWORD"])
    s.add(Resume(
        id="r1", filename_original="cv.pdf", filename_stored="cv.pdf", name="ML resume",
        version="v3", role_profile="ML", extracted_skills=SKILLS, extracted_text=TEXT,
        uploaded_at=now,
    ))
    for i, company in enumerate(["Northwind", "Contoso", "Fabrikam", "Tailspin", "Initech"], 1):
        s.add(Job(
            id=i, source="lever", company=company, title="ML Engineer", location="Remote",
            url=f"https://example.com/{i}", role_tag="ML", tech_tags=SKILLS, jd_text=TEXT,
            match_score=None if company == "Tailspin" else 0.8,
            scraped_at=now - timedelta(minutes=i),
        ))
    s.flush()
    # Applied ten days ago: a follow-up is due.
    s.add(TrackerState(
        job_id=5, stage="Applied", saved_at=now - timedelta(days=11),
        applied_at=now - timedelta(days=10), hidden=False, position=1, updated_at=now,
    ))

uvicorn.run("job_hunt.api.app:app", port=int(sys.argv[1]), log_level="warning")
