import sqlite3

from expense_core import ExpenseLoader, ExpenseError

SCHEMA = """
DROP VIEW IF EXISTS v_monthly_spending;
DROP TABLE IF EXISTS budgets;
DROP TABLE IF EXISTS expenses;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;

CREATE TABLE users (user_id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE categories (category_id INTEGER PRIMARY KEY, category_name TEXT UNIQUE NOT NULL);
CREATE TABLE expenses (
    expense_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    category_id INTEGER NOT NULL REFERENCES categories(category_id),
    description TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    expense_date TEXT NOT NULL
);
CREATE TABLE budgets (
    budget_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    category_id INTEGER NOT NULL REFERENCES categories(category_id),
    monthly_limit REAL NOT NULL
);
CREATE VIEW v_monthly_spending AS
SELECT user_id, strftime('%Y-%m', expense_date) AS month, SUM(amount) AS total
FROM expenses GROUP BY user_id, month;
"""

QUERIES = {
    "Spending by category (JOIN, GROUP BY)": """
        SELECT c.category_name, SUM(e.amount) AS total
        FROM expenses e JOIN categories c ON e.category_id = c.category_id
        GROUP BY c.category_name ORDER BY total DESC""",
    "Categories over 500 (HAVING)": """
        SELECT c.category_name, SUM(e.amount) AS total
        FROM expenses e JOIN categories c ON e.category_id = c.category_id
        GROUP BY c.category_name HAVING SUM(e.amount) > 500""",
    "Above-average expenses (subquery)": """
        SELECT description, amount FROM expenses
        WHERE amount > (SELECT AVG(amount) FROM expenses)""",
    "Budget check (LEFT JOIN)": """
        SELECT c.category_name, strftime('%Y-%m', e.expense_date) AS month,
               b.monthly_limit, COALESCE(SUM(e.amount), 0) AS spent
        FROM budgets b
        JOIN categories c ON b.category_id = c.category_id
        LEFT JOIN expenses e
               ON e.category_id = b.category_id AND e.user_id = b.user_id
        GROUP BY b.budget_id, month""",
    "Monthly spending (view)": "SELECT month, total FROM v_monthly_spending ORDER BY month",
}


def save(conn, expenses):
    conn.executescript(SCHEMA)
    for e in expenses:
        # ? placeholders prevent SQL injection
        conn.execute("INSERT OR IGNORE INTO users VALUES (?, ?)", (e.user_id, f"User {e.user_id}"))
        conn.execute("INSERT OR IGNORE INTO categories (category_name) VALUES (?)", (e.category,))
        cat_id = conn.execute(
            "SELECT category_id FROM categories WHERE category_name = ?", (e.category,)
        ).fetchone()[0]
        conn.execute(
            "INSERT INTO expenses (user_id, category_id, description, amount, expense_date) "
            "VALUES (?, ?, ?, ?, ?)",
            (e.user_id, cat_id, e.description, e.amount, e.expense_date),
        )
    # sample budget: Rs. 500 per month on Food
    conn.execute(
        "INSERT INTO budgets (user_id, category_id, monthly_limit) "
        "SELECT 1, category_id, 500 FROM categories WHERE category_name = ?", ("Food",)
    )
    conn.commit()


def show_index_effect(conn):
    query = "EXPLAIN QUERY PLAN SELECT * FROM expenses WHERE expense_date BETWEEN '2026-01-01' AND '2026-01-31'"
    print("\nBefore index:", conn.execute(query).fetchall()[0][-1])
    conn.execute("CREATE INDEX idx_expenses_date ON expenses(expense_date)")
    print("After index: ", conn.execute(query).fetchall()[0][-1])


def main():
    try:
        expenses = ExpenseLoader("expenses.csv").load()
        conn = sqlite3.connect("expenses.db")
        try:
            save(conn, expenses)
            print(f"Saved {len(expenses)} expenses to expenses.db")
            for title, sql in QUERIES.items():
                print(f"\n{title}")
                for row in conn.execute(sql):
                    print("  ", row)
            show_index_effect(conn)
        finally:
            conn.close()
    except (ExpenseError, sqlite3.Error) as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()