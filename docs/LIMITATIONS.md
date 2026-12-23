# Known limitations

- **One user, one server.** There is one password, and the API must run as one process.
- **Job sites change.** Scrapers can stop working without notice. A failed source is
  reported and the others continue. The automated tests do not call live sites or Gmail.
- **Replies are not detected.** Move the job yourself when a company answers.
- **Reminders are only shown in the app.** There are no push messages or emails.
- **Two older parts are separate.** The Streamlit dashboard, `jobos follow-up`,
  `jobos ghost` and `jobos agent` use the older `Application` table and do not see
  changes made on the website. `jobos ingest` fills a table the website does not show;
  use `jobos scrape`.
- **Alembic cannot build a new database.** The app uses `db_migrate.py` instead. The
  `alembic/` folder is kept for its history.
- **Resume text comes from the PDF's own text.** A scanned page gives no skills.
- **Desktop first.** The site is not yet fitted to small phone screens.
