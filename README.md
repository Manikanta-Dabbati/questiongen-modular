# QuestionGEN — AI Quiz & Contest Platform

**QuestionGEN** helps students, teachers, and study groups turn notes, PDFs, or any topic into **multiple-choice quizzes (MCQs)** — complete with timed contests, leaderboards, and downloadable PDF question sheets.

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg?logo=python&logoColor=white)](requirements.txt)
[![Flask](https://img.shields.io/badge/Flask-Blueprints-000000.svg?logo=flask&logoColor=white)](app/__init__.py)
[![MongoDB](https://img.shields.io/badge/MongoDB-PyMongo-47A248.svg?logo=mongodb&logoColor=white)](app/database.py)
[![Ollama](https://img.shields.io/badge/AI-Ollama%20%28llama3%29-111827.svg)](app/services/ollama_service.py)
[![Status](https://img.shields.io/badge/Status-Ongoing-amber.svg)](#what-works-today)

---

## What It Does (In Plain English)

- **Turn study material into quizzes:** Paste text, upload a `.txt` / `.pdf` file, or enter a topic and let AI generate practice MCQs.
- **Take quizzes & export PDFs:** Answer questions right in the browser, see scores saved in your history, and export question papers to PDF.
- **Host contests with friends:** Create public or password-protected private quiz contests and compare scores on a leaderboard.
- **Admin panel:** Manage users, roles, and generated quiz history from one dashboard.

## What Works Today vs. Still Being Fixed

This modular blueprint version replaces the older single-file `app.py` monolith. The migration is **partially complete**, so it sits in `Ongoing`:

| Feature | Status | Notes |
|---|---|---|
| Signup, login & password hashing (`werkzeug`) | Working | Role-based decorators (`login_required`, `admin_required`) |
| MCQ generation via local Ollama (`llama3`) + PDF/TXT upload | Working | `app/services/ollama_service.py` (Gemini & OpenAI service files also exist but aren't wired in yet) |
| Contest creation, join, delete & leaderboard routes | Working (minor links being updated) | `contest_list.html` delete link fixed; `contest_quiz_results.html` link params still need aligning |
| Global leaderboard & Admin panel | Working | MongoDB aggregations + CLI admin helper (`create_admin.py`) |
| User profile & dashboard blueprint (`app/routes/user.py`) | Needs finishing | Renders missing templates (`user_dashboard.html`, `profile.html`); `update_profile` is a stub |
| Template `url_for()` links from monolith migration | Needs finishing | A few older templates still use un-namespaced endpoint names & mismatched result keys |
| CSRF protection, error guards & automated tests | Not built yet | Planned next steps |

## How It Connects

```mermaid
flowchart LR
    U["Student / Teacher / Admin"] --> W["Flask Blueprints\n(auth, core, mcq, contest, admin, user)"]
    W --> AI["Ollama llama3\n(local AI service)"]
    W --> PDF["PyPDF2 & xhtml2pdf\n(Upload / Export)"]
    W --> DB[("MongoDB\nUsers, Quizzes & Contests")]
```

## How to Run It Yourself

1. **Prerequisites:** Python 3.10+, **MongoDB** running locally, and **Ollama** running with `llama3` pulled (`ollama pull llama3`).
2. **Install packages:**
   ```bash
   python -m venv venv
   venv\Scripts\Activate.ps1   # or source venv/bin/activate
   pip install -r requirements.txt
   ```
3. **Configure `.env`:**
   ```bash
   cp .env.example .env
   ```
   Set a strong `SECRET_KEY` and your `MONGO_URI` (defaults to `mongodb://localhost:27017/QuestionGEN`).
4. **Create an admin account (optional):**
   ```bash
   python create_admin.py
   ```
5. **Start the app:**
   ```bash
   python run.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

---

*Note: This codebase is a modular refactor of the original monolithic `QuestionGEN` prototype.*
