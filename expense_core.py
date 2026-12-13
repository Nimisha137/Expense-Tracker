import csv
import logging
import re
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


class ExpenseError(Exception):
    """Base class for project errors."""


class InvalidFileError(ExpenseError):
    """Raised when the input file is missing or has wrong columns."""


class InvalidExpenseError(ExpenseError):
    """Raised when a single expense row is invalid."""


ACCOUNT_RE = re.compile(r"\b\d{9,18}\b")


def clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def mask_account_numbers(text: str) -> str:
    return ACCOUNT_RE.sub("[ACCOUNT]", text)


@dataclass
class Expense:
    user_id: int
    description: str
    amount: float
    expense_date: str
    category: str = "Uncategorized"

    def __post_init__(self):
        if not self.description:
            raise InvalidExpenseError("Empty description")
        if self.amount <= 0:
            raise InvalidExpenseError(f"Amount must be positive: {self.amount}")
        datetime.strptime(self.expense_date, "%Y-%m-%d")


class ExpenseLoader:
    REQUIRED = {"user_id", "description", "amount", "expense_date", "category"}

    def __init__(self, path: str):
        self.path = path

    def load(self) -> list[Expense]:
        expenses, skipped = [], 0
        try:
            with open(self.path, newline="", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames or not self.REQUIRED <= set(reader.fieldnames):
                    raise InvalidFileError(f"CSV must contain columns: {self.REQUIRED}")
                for line_no, row in enumerate(reader, start=2):
                    try:
                        expenses.append(Expense(
                            user_id=int(row["user_id"]),
                            description=mask_account_numbers(clean_text(row["description"])),
                            amount=float(row["amount"]),
                            expense_date=row["expense_date"].strip(),
                            category=row["category"].strip() or "Uncategorized",
                        ))
                    except (ValueError, InvalidExpenseError) as e:
                        skipped += 1
                        logging.warning("Line %d skipped: %s", line_no, e)
        except FileNotFoundError:
            raise InvalidFileError(f"File not found: {self.path}")
        logging.info("Loaded %d expenses, skipped %d", len(expenses), skipped)
        return expenses


class ExpenseManager:
    def __init__(self, expenses: list[Expense]):
        self.expenses = expenses

    def total_spent(self) -> float:
        return round(sum(e.amount for e in self.expenses), 2)

    def total_by_category(self) -> dict:
        totals = defaultdict(float)
        for e in self.expenses:
            totals[e.category] += e.amount
        return {k: round(v, 2) for k, v in totals.items()}

    def total_by_month(self) -> dict:
        totals = defaultdict(float)
        for e in self.expenses:
            totals[e.expense_date[:7]] += e.amount
        return {k: round(v, 2) for k, v in sorted(totals.items())}

    def biggest_expense(self) -> Expense:
        return max(self.expenses, key=lambda e: e.amount)


class MonthlyReport:
    def __init__(self, manager: ExpenseManager):
        self.manager = manager

    def write_report(self, path: str = "report.txt") -> None:
        m = self.manager
        with open(path, "w", encoding="utf-8") as f:
            f.write("Expense Report\n" + "=" * 15 + "\n")
            f.write(f"Total spent: {m.total_spent()}\n\n")
            f.write("By category:\n")
            for cat, amt in m.total_by_category().items():
                f.write(f"  {cat}: {amt}\n")
            f.write("\nBy month:\n")
            for month, amt in m.total_by_month().items():
                f.write(f"  {month}: {amt}\n")
            big = m.biggest_expense()
            f.write(f"\nBiggest expense: {big.description} ({big.amount})\n")
        logging.info("Report written to %s", path)


if __name__ == "__main__":
    try:
        data = ExpenseLoader("expenses.csv").load()
        MonthlyReport(ExpenseManager(data)).write_report()
        print(f"Done. Processed {len(data)} expenses. See report.txt and app.log")
    except ExpenseError as e:
        logging.error(e)
        print(f"Error: {e}")