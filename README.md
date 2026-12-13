# Expense-Tracker
Python expense tracker that stores expenses in SQLite, masks account numbers, and uses Gemini AI to categorize uncategorized spending.
- Smart Expense Tracker

A Python app that helps you see where your money goes.

It reads expenses from a CSV file, skips bad rows, hides account numbers, and saves the data in a SQLite database. Gemini AI fills in missing categories.

- Tech stack
Python, SQLite, Gemini API

- How to run
1. pip install google-genai python-dotenv
2. Add GEMINI_API_KEY=your-key to a .env file
3. python expense_db.py
4. python expense_ai.py
