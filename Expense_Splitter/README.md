# Expense Splitter – Smart Group Expense Management System

## Run the project
1. Install Python 3.9+.
2. Extract the ZIP and open a terminal inside `Expense_Splitter`.
3. (Recommended) Create a virtual environment: `py -m venv venv`
4. Activate it on Windows: `venv\Scripts\activate`
5. Install Flask: `pip install -r requirements.txt`
6. Start: `python app.py`
7. Visit `http://127.0.0.1:5000`.

The project uses Python, Flask, HTML, CSS and Python's built-in JSON module. No JavaScript, Node, React, MySQL or Streamlit is used.

## Important functions
- `read_json()` reads a JSON file and handles missing or invalid files.
- `save_json()` stores Python lists and dictionaries permanently in JSON.
- `seed_sample_data()` creates the requested College Friends group and four sample expenses on first run.
- `group_expenses()` filters expenses belonging to one group.
- `calculate_balances()` credits the payer with the full amount and debits every participant by their equal share. Positive balance means receive; negative means owe.
- `simplify_settlements()` matches debtors and creditors to suggest a short transfer list.
- Flask route functions receive forms, validate data, save updates and render each page.

## Example calculation
For a ₹1,200 dinner shared by four people, each person's share is ₹300. If Rahul paid, Rahul has a net credit of ₹900 for this expense; Aman, Priya and Rohan each have a debit of ₹300.

## Project flowchart
```text
START → Read groups.json and expenses.json → Dashboard
                                      ↓
                         User selects an operation
          ┌───────────────┬───────────┼────────────┬─────────────┐
       Groups         Add expense  Balances    Reports      Transactions
          ↓               ↓           ↓           ↓              ↓
      Validate        Validate    Calculate    Group by       List / delete
      Save JSON       Split share  balances     category/month expense
          └───────────────┴───────────┴────────────┴──────────────┘
                                      ↓
                              Save JSON changes
                                      ↓
                                     END
```

## Viva questions and answers
1. **What is Flask?** A lightweight Python framework for building web applications.
2. **Why JSON?** It stores structured data in readable text and Python includes the `json` module.
3. **What is a Flask route?** A URL connected to a Python function.
4. **What is a dictionary?** A Python key-value data structure used here for groups and expenses.
5. **How is an equal share calculated?** Expense amount divided by the number of participants.
6. **What does a positive balance mean?** The member should receive money.
7. **What does a negative balance mean?** The member owes money.
8. **What is settlement simplification?** Matching debtors with creditors to reduce transfers.
9. **How is data retained after restart?** It is written to JSON files on disk.
10. **What is exception handling?** Handling errors safely using `try` and `except`.
11. **What does HTML do?** Defines page structure and content.
12. **What does CSS do?** Controls layout, colors, spacing and responsive design.
13. **What is Jinja?** Flask's template syntax for displaying Python data inside HTML.
14. **Why recalculate balances?** Balances are derived from the saved expense ledger, so changes are reflected automatically.
15. **What is file handling?** Reading and writing files using Python functions such as `open()`.

## Scope
This is a local, single-workspace educational project, not a production multi-user service. The Mark Settled action records a settlement entry in the expense ledger. As with any real payment tracker, the user should only mark a transfer after it has actually happened.
