# Expense Tracker

A simple command-line application to track and manage your monthly expenses while staying within your budget.

## Features

- **Budget Management**: Set a monthly budget at the start
- **Expense Tracking**: Log expenses with name, amount, and category
- **Category Organization**: Categorize expenses (Food, Transportation, Entertainment, Utilities, Other)
- **Expense Summary**: View total spending by category
- **Budget Analysis**: 
  - Track remaining budget
  - Calculate daily spending limit for the rest of the month
  - Get alerts when budget is exceeded
- **Persistent Storage**: Expenses are saved to `expenses.csv` for future reference

## How It Works

1. **Start the Application**: Run the program and enter your monthly budget
2. **Log an Expense**: Input the expense name, amount, and select a category
3. **View Summary**: The app automatically reads all expenses from the CSV file and displays:
   - Total spending by category
   - Total amount spent
   - Remaining budget
   - Daily budget for the rest of the month (if within budget)

## Installation

```bash
# Clone or download the project
cd expense-tracker

# Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate

# No external dependencies required - uses only Python standard library
```

## Usage

Run the application:

```bash
python expense_tracker.py
```

Follow the prompts:

1. Enter your monthly budget (e.g., `5000`)
2. Enter expense details:
   - **Expense Name**: What you spent money on (e.g., "Groceries")
   - **Expense Amount**: How much you spent (e.g., `150.50`)
   - **Category**: Select from:
     - 1. Food
     - 2. Transportation
     - 3. Entertainment
     - 4. Utilities
     - 5. Other

The app will then display a summary of all your expenses and budget status.

## Example

```
Welcome to my Expense Tracker!
Now starting the program...
Enter your budget for the month: 5000
Your budget for the month is $5000.00
Please enter the details of your expense.
Expense Name: Groceries
Expense Amount: 150.50
Entered expense name as Groceries
Entered expense amount as 150.50
Select a category for your expense:
    1. Food
    2. Transportation
    3. Entertainment
    4. Utilities
    5. Other
Enter a category number (1 - 5): 1

Summarizing expenses from file...
Expenses by category:
    Food: $150.50
Total money spent: $150.50
Remaining budget: $4849.50
You can spend $156.44 per day for the rest of the month to stay within your budget.
```

## Files

- `expense_tracker.py` - Main application with all core logic
- `expense.py` - Expense class definition
- `expenses.csv` - Data file storing all logged expenses (auto-created)