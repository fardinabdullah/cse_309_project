# Smart Workspace Manager

A web app for keeping research papers and documents in one place. Group them into workspaces, search inside every PDF at once, and pick up reading where you left off.

**Try it:** https://fardinabdullah.github.io/cse_309_project/ (create an account to start), or [open the demo workspace](https://fardinabdullah.github.io/cse_309_project/#/shared/demo) without signing up. The server is on a free plan. A scheduled job visits it every 10 minutes to keep it awake, but if it has fallen asleep the first visit can take up to a minute.

![A workspace showing paper counts, years, first authors and topics rated by difficulty](docs/screenshot.jpg)

## What it does

- **Papers:** upload PDFs one at a time or in bulk. The app makes a best guess at the title, authors, year and sections, and you can correct them.
- **arXiv:** search arXiv by keywords, or paste an id or link, to add a paper with its PDF, title, authors and abstract.
- **DOI import:** add a paper's details from Crossref. This doesn't download the PDF.
- **Organise:** mark papers as to read, reading or done, star them, tag them, and filter or sort the list.
- **Notes:** write notes on a paper, optionally linked to a page.
- **Citations and export:** copy a paper's APA or BibTeX citation, export a workspace as a `.bib` file, and export notes as Markdown.
- **Search:** find text across all the PDFs in a workspace, or inside one paper.
- **Reading progress:** saves your page, shows which sections you've finished, and jumps to a section.
- **Topics:** rate topics as hard, moderate or easy, and find the papers behind each one.
- **Documents:** store other files, and preview PDFs, images and text.
- **Accounts:** each workspace is private to its owner. You can change your password or delete your account and everything in it.
- **Safeguards:** sign-in pauses after repeated wrong passwords, the same file isn't stored twice in a workspace, and each account has 100 MB of storage.
- **Sharing:** create a read-only link to a workspace for a supervisor or study group. They see the papers, PDFs, progress and notes without an account, and you can turn the link off at any time.
- **Feedback:** the Feedback button sends ideas and problem reports straight to the project's database.

## How it's built

| Part | Technology |
|---|---|
| Frontend | React, Vite, Axios |
| Backend | FastAPI, pdfplumber |
| Database | MongoDB, through Motor |
| Sign-in | JWT, with bcrypt password hashes |

```
backend/
  routes/      HTTP endpoints
  services/    PDF reading, search, progress and topic logic
  utils/       sign-in, workspace ownership and file storage
  tests/
frontend/src/
  api/         one shared client that handles tokens and expired sessions
  components/
  utils/       citation formats
docs/          requirements, design and test plan
```

## Run it locally

You need Python 3.11, Node.js 22 and a MongoDB database.

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then set SECRET_KEY
uvicorn main:app --reload
```

The API runs at `http://127.0.0.1:8000`, with interactive docs at `/docs`. It won't start without a `SECRET_KEY`.

**Frontend**

```bash
cd frontend
npm install
npm run dev
```

## Deployment

Pushing to `main` runs the tests, then publishes the frontend to GitHub Pages. Render rebuilds the backend from `render.yaml`; it needs `MONGO_URL`, `SECRET_KEY` and `CORS_ORIGINS`.

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

The tests use an in-memory database. They cover sign-in and forged tokens, access between users, share links and the demo, uploads, search, saved progress, topics, editing, notes, arXiv and DOI import, and the account and storage safeguards.

## Known limitations

- Uploaded files are stored in MongoDB, so they survive server restarts. Each file can be up to 15 MB, each account up to 100 MB, and a free MongoDB Atlas database holds 512 MB in total.
- There is no password reset by email yet, because the app doesn't send email.
- Title, author and section detection uses simple text rules, so unusual layouts can be read wrongly.
- Scanned PDFs without a text layer can't be searched.

## Background

I built this for the CSE 309 software engineering course. The [`docs`](docs) folder holds the course documents, from the problem statement to the test plan. They describe the original plan, so some details differ from the finished app.
