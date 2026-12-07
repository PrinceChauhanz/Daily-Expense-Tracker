import calendar
import csv
import io
import json
import os
import sqlite3
import threading
import webbrowser
from datetime import date, datetime, timedelta
from flask import Flask, Response, jsonify, render_template, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "expenses.db")

app = Flask(__name__)

DEFAULT_CATEGORIES = [
    ("Food", "#2E7D32"),
    ("Junk Food", "#D84315"),
    ("Bills", "#1565C0"),
    ("Education", "#6A1B9A"),
    ("Shopping", "#AD1457"),
    ("Travel", "#00838F"),
    ("Transportation", "#455A64"),
    ("Other", "#795548"),
]

EXTRA_PALETTE = [
    "#37474F", "#558B2F", "#EF6C00", "#283593",
    "#00695C", "#8E24AA", "#C62828", "#4E342E"
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                color TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                note TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date)")
        count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO categories (name, color) VALUES (?, ?)",
                DEFAULT_CATEGORIES,
            )


def get_period_bounds(ref_date: date, period: str):
    if period == "daily":
        return ref_date, ref_date, ref_date.strftime("%d %b %Y")
    if period == "weekly":
        start = ref_date - timedelta(days=ref_date.weekday())
        end = start + timedelta(days=6)
        label = f"{start.strftime('%d %b')} - {end.strftime('%d %b %Y')}"
        return start, end, label
    if period == "monthly":
        last_day = calendar.monthrange(ref_date.year, ref_date.month)[1]
        start = date(ref_date.year, ref_date.month, 1)
        end = date(ref_date.year, ref_date.month, last_day)
        return start, end, ref_date.strftime("%B %Y")
    # yearly
    start = date(ref_date.year, 1, 1)
    end = date(ref_date.year, 12, 31)
    return start, end, str(ref_date.year)


def sum_range(conn, start: date, end: date, category: str = "all"):
    if category and category != "all":
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE date BETWEEN ? AND ? AND category = ?",
            (start.isoformat(), end.isoformat(), category),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE date BETWEEN ? AND ?",
            (start.isoformat(), end.isoformat()),
        ).fetchone()
    return round(float(row[0]), 2)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/categories", methods=["GET", "POST"])
def handle_categories():
    if request.method == "GET":
        with get_db() as conn:
            rows = conn.execute("SELECT id, name, color FROM categories ORDER BY id ASC").fetchall()
        return jsonify([dict(r) for r in rows])

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    color = (data.get("color") or "").strip()

    if not name:
        return jsonify({"error": "Category name zaroori hai."}), 400

    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM categories WHERE LOWER(name) = LOWER(?)", (name,)
        ).fetchone()
        if existing:
            return jsonify({"error": "Yeh category pehle se maujood hai."}), 409

        if not color:
            count = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
            color = EXTRA_PALETTE[count % len(EXTRA_PALETTE)]

        cur = conn.execute(
            "INSERT INTO categories (name, color) VALUES (?, ?)", (name, color)
        )
        return jsonify({"id": cur.lastrowid, "name": name, "color": color}), 201


@app.route("/api/dashboard", methods=["GET"])
def dashboard():
    period = request.args.get("period", "monthly")
    if period not in ("daily", "weekly", "monthly", "yearly"):
        period = "monthly"

    ref_str = request.args.get("ref_date") or date.today().isoformat()
    try:
        ref = datetime.strptime(ref_str, "%Y-%m-%d").date()
    except ValueError:
        ref = date.today()

    category_filter = request.args.get("category", "all")

    with get_db() as conn:
        cat_rows = conn.execute("SELECT name, color FROM categories").fetchall()
        cat_colors = {r["name"]: r["color"] for r in cat_rows}

        d_start, d_end, _ = get_period_bounds(ref, "daily")
        w_start, w_end, _ = get_period_bounds(ref, "weekly")
        m_start, m_end, _ = get_period_bounds(ref, "monthly")
        y_start, y_end, _ = get_period_bounds(ref, "yearly")

        summary = {
            "daily": sum_range(conn, d_start, d_end, category_filter),
            "weekly": sum_range(conn, w_start, w_end, category_filter),
            "monthly": sum_range(conn, m_start, m_end, category_filter),
            "yearly": sum_range(conn, y_start, y_end, category_filter),
        }

        p_start, p_end, p_label = get_period_bounds(ref, period)

        # Category breakdown for pie chart (always shows all categories for active period)
        pie_rows = conn.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE date BETWEEN ? AND ?
            GROUP BY category
            ORDER BY total DESC
            """,
            (p_start.isoformat(), p_end.isoformat()),
        ).fetchall()

        pie_grand_total = sum(float(r["total"]) for r in pie_rows)
        category_breakdown = []
        for r in pie_rows:
            val = round(float(r["total"]), 2)
            pct = round((val / pie_grand_total) * 100, 1) if pie_grand_total > 0 else 0.0
            category_breakdown.append(
                {
                    "category": r["category"],
                    "color": cat_colors.get(r["category"], "#607D8B"),
                    "total": val,
                    "percentage": pct,
                }
            )

        # Trend data
        trend = []
        if period == "daily":
            t_start = ref - timedelta(days=6)
            t_end = ref
            trend_title = "Last 7 Days Trend"
            query = "SELECT date, COALESCE(SUM(amount), 0) AS total FROM expenses WHERE date BETWEEN ? AND ?"
            params = [t_start.isoformat(), t_end.isoformat()]
            if category_filter != "all":
                query += " AND category = ?"
                params.append(category_filter)
            query += " GROUP BY date"
            by_date = {r["date"]: round(float(r["total"]), 2) for r in conn.execute(query, params).fetchall()}
            for i in range(7):
                day = t_start + timedelta(days=i)
                trend.append({"label": day.strftime("%d %b"), "full": day.strftime("%d %b %Y"), "total": by_date.get(day.isoformat(), 0.0)})
        elif period == "weekly":
            trend_title = f"Weekly Trend ({p_label})"
            query = "SELECT date, COALESCE(SUM(amount), 0) AS total FROM expenses WHERE date BETWEEN ? AND ?"
            params = [p_start.isoformat(), p_end.isoformat()]
            if category_filter != "all":
                query += " AND category = ?"
                params.append(category_filter)
            query += " GROUP BY date"
            by_date = {r["date"]: round(float(r["total"]), 2) for r in conn.execute(query, params).fetchall()}
            for i in range(7):
                day = p_start + timedelta(days=i)
                trend.append({"label": day.strftime("%a"), "full": day.strftime("%a, %d %b %Y"), "total": by_date.get(day.isoformat(), 0.0)})
        elif period == "monthly":
            trend_title = f"Daily Trend ({p_label})"
            query = "SELECT date, COALESCE(SUM(amount), 0) AS total FROM expenses WHERE date BETWEEN ? AND ?"
            params = [p_start.isoformat(), p_end.isoformat()]
            if category_filter != "all":
                query += " AND category = ?"
                params.append(category_filter)
            query += " GROUP BY date"
            by_date = {r["date"]: round(float(r["total"]), 2) for r in conn.execute(query, params).fetchall()}
            days_in_month = (p_end - p_start).days + 1
            for i in range(days_in_month):
                day = p_start + timedelta(days=i)
                trend.append({"label": str(day.day), "full": day.strftime("%d %b %Y"), "total": by_date.get(day.isoformat(), 0.0)})
        else:
            trend_title = f"Monthly Trend ({p_label})"
            query = "SELECT substr(date, 1, 7) AS ym, COALESCE(SUM(amount), 0) AS total FROM expenses WHERE date BETWEEN ? AND ?"
            params = [p_start.isoformat(), p_end.isoformat()]
            if category_filter != "all":
                query += " AND category = ?"
                params.append(category_filter)
            query += " GROUP BY ym"
            by_month = {r["ym"]: round(float(r["total"]), 2) for r in conn.execute(query, params).fetchall()}
            for m in range(1, 13):
                ym = f"{ref.year}-{m:02d}"
                m_name = date(ref.year, m, 1).strftime("%b")
                trend.append({"label": m_name, "full": f"{m_name} {ref.year}", "total": by_month.get(ym, 0.0)})

        # Expense rows for active period
        list_query = "SELECT id, date, category, amount, note FROM expenses WHERE date BETWEEN ? AND ?"
        list_params = [p_start.isoformat(), p_end.isoformat()]
        if category_filter != "all":
            list_query += " AND category = ?"
            list_params.append(category_filter)
        list_query += " ORDER BY date DESC, id DESC"
        exp_rows = conn.execute(list_query, list_params).fetchall()

        expenses = [
            {
                "id": r["id"],
                "date": r["date"],
                "category": r["category"],
                "color": cat_colors.get(r["category"], "#607D8B"),
                "amount": round(float(r["amount"]), 2),
                "note": r["note"],
            }
            for r in exp_rows
        ]

    return jsonify(
        {
            "period": period,
            "period_label": p_label,
            "ref_date": ref.isoformat(),
            "summary": summary,
            "category_breakdown": category_breakdown,
            "trend_title": trend_title,
            "trend": trend,
            "expenses": expenses,
        }
    )


@app.route("/api/expenses", methods=["POST"])
def add_expense():
    data = request.get_json(silent=True) or {}
    exp_date = (data.get("date") or "").strip()
    category = (data.get("category") or "").strip()
    note = (data.get("note") or "").strip()

    try:
        datetime.strptime(exp_date, "%Y-%m-%d")
    except ValueError:
        return jsonify({"error": "Date format sahi nahi hai (YYYY-MM-DD)."}), 400

    try:
        amount = round(float(data.get("amount")), 2)
        if amount <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Amount 0 se bada number hona chahiye."}), 400

    if not category:
        return jsonify({"error": "Category select karein."}), 400

    with get_db() as conn:
        cur = conn.execute(
            "INSERT INTO expenses (date, category, amount, note) VALUES (?, ?, ?, ?)",
            (exp_date, category, amount, note),
        )
        return jsonify({"id": cur.lastrowid}), 201


@app.route("/api/expenses/<int:expense_id>", methods=["PUT", "DELETE"])
def modify_expense(expense_id):
    if request.method == "DELETE":
        with get_db() as conn:
            conn.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        return jsonify({"status": "deleted"})

    data = request.get_json(silent=True) or {}
    exp_date = (data.get("date") or "").strip()
    category = (data.get("category") or "").strip()
    note = (data.get("note") or "").strip()

    try:
        datetime.strptime(exp_date, "%Y-%m-%d")
        amount = round(float(data.get("amount")), 2)
        if amount <= 0 or not category:
            raise ValueError
    except (TypeError, ValueError):
        return jsonify({"error": "Valid date, category aur amount enter karein."}), 400

    with get_db() as conn:
        conn.execute(
            "UPDATE expenses SET date = ?, category = ?, amount = ?, note = ? WHERE id = ?",
            (exp_date, category, amount, note, expense_id),
        )
    return jsonify({"status": "updated"})


@app.route("/api/export/csv", methods=["GET"])
def export_csv():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, date, category, amount, note FROM expenses ORDER BY date DESC, id DESC"
        ).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Date", "Category", "Amount (INR)", "Note"])
    for r in rows:
        writer.writerow([r["id"], r["date"], r["category"], r["amount"], r["note"]])

    csv_bytes = output.getvalue().encode("utf-8-sig")
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=expenses_backup.csv"},
    )


@app.route("/api/export/json", methods=["GET"])
def export_json():
    with get_db() as conn:
        rows = conn.execute(
            "SELECT id, date, category, amount, note FROM expenses ORDER BY date DESC, id DESC"
        ).fetchall()
    payload = json.dumps([dict(r) for r in rows], indent=2, ensure_ascii=False)
    return Response(
        payload,
        mimetype="application/json",
        headers={"Content-Disposition": "attachment; filename=expenses_backup.json"},
    )


if __name__ == "__main__":
    init_db()
    url = "http://127.0.0.1:5050"
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    print(f"Expense Tracker chal raha hai: {url}")
    print(f"Local database file: {DB_PATH}")
    print("Band karne ke liye is window ko close karein ya Ctrl+C dabayein.")
    app.run(host="127.0.0.1", port=5050, debug=False)