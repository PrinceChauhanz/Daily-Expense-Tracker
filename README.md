# Daily Expense Tracker

An offline-first personal finance and daily expense tracking web application built with **Python**, **Flask**, **SQLite**, and **HTML5 Canvas**. Designed with a clean, solid-matte light interface (`#6CB4EE` sky blue and `#00FA9A` spring green accents), it records daily expenses locally in INR (`₹`), computes multi-timeframe spending summaries, and renders interactive visualizations without relying on external cloud services or frontend CDNs.

---

## Key Features

- **Local-First SQLite Storage:** Every transaction is automatically written to a local `expenses.db` file on your machine with zero cloud sync or external telemetry.
- **Quick Expense Logging & Editing:** Add, edit, or delete entries with Date, Category, Amount (`₹`), and an optional Note.
- **Built-in & Custom Categories:** Pre-configured with `Food`, `Junk Food`, `Bills`, `Education`, `Shopping`, `Travel`, `Transportation`, and `Other`, plus an inline creator to add custom categories with custom color tags.
- **Multi-Period KPI Summaries:** View instant totals for **Daily**, **Weekly** (Monday–Sunday), **Monthly**, and **Yearly** ranges anchored to any selectable reference date.
- **Zero-Dependency Interactive Visualizations:**
  - **Category Breakdown Doughnut Chart:** Displays category-wise spending share with percentage splits and hover tooltips.
  - **Spending Trend Chart:** Combines bar charts and a trend-line overlay across the active timeframe (last 7 days, weekly days, month days, or all 12 months).
- **Search & Category Filtering:** Filter the transaction ledger by category or live-search across notes and category names.
- **One-Click Backups:** Export your complete transaction history anytime as `expenses_backup.csv` or `expenses_backup.json`.
- **One-Click Windows Launcher:** Includes `start_app.bat` to automatically provision a local virtual environment, install Flask on first run, and open the dashboard in your default browser.

---

## Tech Stack

- **Backend:** Python 3, Flask
- **Database:** SQLite3 (`sqlite3` standard library)
- **Frontend:** HTML5, CSS3 (Custom Properties), Vanilla JavaScript
- **Charts & Graphics:** Native HTML5 Canvas API & inline SVG icons

---

## Project Structure

```text
Daily-Expense-Tracker/
├── app.py                  # Flask server, SQLite schema, REST API, and CSV/JSON exporters
├── start_app.bat           # Windows 1-click setup and launcher script
├── .gitignore              # Excludes local database and virtual environment from Git
├── README.md               # Project documentation
└── templates/
    └── index.html          # Single-page UI, CSS theme, and HTML5 Canvas chart engine
```

---

## Getting Started

### Prerequisites

- **Python 3.8+** installed and added to your system `PATH`
- Internet access is required **only once** during initial setup to install `Flask`; daily usage runs completely offline.

### Option A: One-Click Launch (Windows)

1. Clone or download this repository:
   ```bash
   git clone [https://github.com/PrinceChauhanz/Daily-Expense-Tracker.git](https://github.com/PrinceChauhanz/Daily-Expense-Tracker.git)
   cd Daily-Expense-Tracker
   ```
2. Double-click **`start_app.bat`**.
   - On the first run, it creates a local `venv` folder and installs `flask`.
   - It then starts the local server on `http://127.0.0.1:5050` and automatically opens the app in your browser.

### Option B: Manual Setup (Windows / macOS / Linux)

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS / Linux:
   source venv/bin/activate
   ```
2. Install Flask:
   ```bash
   pip install flask
   ```
3. Run the application:
   ```bash
   python app.py
   ```
4. Open `http://127.0.0.1:5050` in your browser if it does not open automatically.

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the main dashboard UI (`templates/index.html`) |
| `GET` | `/api/categories` | Fetches all available expense categories and colors |
| `POST` | `/api/categories` | Creates a new custom category |
| `GET` | `/api/dashboard` | Returns period summaries, pie breakdown, trend series, and filtered entries |
| `POST` | `/api/expenses` | Adds a new expense record to `expenses.db` |
| `PUT` | `/api/expenses/<id>` | Updates an existing expense record |
| `DELETE` | `/api/expenses/<id>` | Deletes an expense record by ID |
| `GET` | `/api/export/csv` | Downloads all expenses as `expenses_backup.csv` |
| `GET` | `/api/export/json` | Downloads all expenses as `expenses_backup.json` |

---

## Privacy & Local Data

- Your financial records are stored locally inside `expenses.db` in the project directory.
- Keep `expenses.db` and `venv/` listed in `.gitignore` so personal transaction history is never pushed to public repositories.

---

## Author

**Prince Chauhan** — [GitHub (@PrinceChauhanz)](https://github.com/PrinceChauhanz)
