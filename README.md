# Smart Workspace Manager

A web app for keeping research papers and documents in one place. Group them into workspaces, search inside every PDF at once, and pick up reading where you left off.

![A workspace showing paper counts, years, first authors and topics rated by difficulty](docs/screenshot.jpg)

## What it does

- **Papers:** upload PDFs one at a time or in bulk. The app makes a best guess at the title, authors, year and sections.
- **DOI import:** add a paper's details from Crossref. This doesn't download the PDF.
- **Search:** find text across all the PDFs in a workspace, or inside one paper.
- **Reading progress:** saves your page and shows which sections you've finished.
- **Topics:** rate topics as hard, moderate or easy, and find the papers behind each one.
- **Documents:** store other files, and preview PDFs, images and text.
- **Accounts:** each workspace is private to its owner.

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

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest
```

The tests use an in-memory database. They cover sign-in and forged tokens, access between users, uploads, search, saved progress, topics and DOI import.

## Known limitations

- Uploaded files are stored on the server's disk. On hosts with temporary storage, such as Render's free plan, they are lost when the server restarts. Object storage or GridFS would fix this.
- Title, author and section detection uses simple text rules, so unusual layouts can be read wrongly.
- Scanned PDFs without a text layer can't be searched.

## Background

I built this for the CSE 309 software engineering course. The [`docs`](docs) folder holds the course documents, from the problem statement to the test plan. They describe the original plan, so some details differ from the finished app.
