# 5-minute demo

Uses real jobs from the internet; there is no sample data.

1. Start the app and set a password (see the README).
2. Get jobs: `uv run jobos scrape --source hn careers`
   (Docker: `docker compose run --rm scraper jobos scrape --source hn careers`).
   The last lines say how many were found, or why a source failed.
3. Open <http://localhost:3000>, sign in, and upload a resume under **resumes**.
4. Open **today**. On the best jobs, point at a row to see its buttons:
   - **Apply** one and choose the resume you used.
   - **Save** one, **skip** one, and **snooze** one for 3 days.
   - Reload the page. Everything stays as you left it.
5. Open **inbox** and press **skipped**. Bring the skipped job back.
6. Open **tracker** and drag the applied job to **Interview**. Click it, add a round
   with a time tomorrow or sooner. **Today** now reminds you to prepare.
7. Click a saved job, write an **introduction** email, and edit it. Close it and open it
   again from **Today**: your text is kept. Copy it, or press **send** if Gmail is connected.
8. In **today**, look at the **weekly review**. It counts what you just did.
9. Stop the API and skip a job. It comes back, with a message that it was not saved.

`web/e2e/daily-loop.spec.ts` runs almost the same steps automatically.
