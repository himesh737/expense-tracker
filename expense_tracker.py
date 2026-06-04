from expense import Expense
import calendar
import datetime


def main():
    print("Welcome to my Expense Tracker!")
    print("Now starting the program...")
    expense_file_path = "expenses.csv"
    budget = float(input("Enter your budget for the month: "))
    print(f"Your budget for the month is ${budget: .2f}")
    # budget = 10000.0

    # Get user input for an expense
    expense=get_user_expense()
    # print(expense)

    # Write the expense to a file
    write_expense_to_file(expense, expense_file_path)

    # Read expenses from the file and display them and summarize them by category
    summarize_expenses_from_file(expense_file_path, budget)


def get_user_expense():
    print("Please enter the details of your expense.")
    expense_name = input("Expense Name: ")
    expense_amount = float(input("Expense Amount: "))
    print(f"Entered expense name as {expense_name}")
    print(f"Entered expense amount as {expense_amount}")

    expense_category = [
        "Food",
        "Transportation",
        "Entertainment",
        "Utilities",
        "Other"
    ]

    while True:
        print("Select a category for your expense:")
        for i, category_name in enumerate(expense_category):
            print(f"    {i+1}. {category_name}")

        value_range = f"1 - {len(expense_category)}"
        # Use try and except if you want to handle the case where the user enters a string/character, instead of an integer.
        selected_index = int(input(f"Enter a category number ({value_range}): ")) - 1
        
        if i in range(len(expense_category)):
            selected_category = expense_category[selected_index]
            new_expense = Expense(name=expense_name, amount=expense_amount, category=selected_category)
            return new_expense
        else:
            print(f"Invalid input for category. Please enter a number between ({value_range}).")


def write_expense_to_file(expense: Expense, expense_file_path):
    print(f"Saving user expense: {expense} to {expense_file_path}...")
    with open(expense_file_path, "a") as file:
        file.write(f"{expense.name}, {expense.amount}, {expense.category}\n")

def summarize_expenses_from_file(expense_file_path, budget):
    print("Summarizing expenses from file...")
    expenses : list[Expense] = []
    with open(expense_file_path, "r") as file:
        lines = file.readlines()
        for line in lines:
            expense_name, expense_amount, expense_category = line.strip().split(",")
            # print(expense_name, expense_amount, expense_category)
            line_expense = Expense(name=expense_name, amount=float(expense_amount), category=expense_category)
            # print(line_expense)
            expenses.append(line_expense)
    # print(expenses)

    amount_by_category = {}
    for expense in expenses:
        key=expense.category
        if key in amount_by_category:
            amount_by_category[key] += expense.amount
        else:
            amount_by_category[key] = expense.amount

    print("Expenses by category:")
    for key, amount in amount_by_category.items():
            print(f"    {key}: ${amount: .2f}")

    total_Spent = sum([x.amount for x in expenses])
    print(f"Total money spent: ${total_Spent: .2f}")

    remaining_budget = budget - total_Spent
    if remaining_budget > 0:
        print(f"Remaining budget: ${remaining_budget: .2f}")
        now = datetime.datetime.now()
        days_in_month = calendar.monthrange(now.year, now.month)[1]
        remaining_days = days_in_month - now.day
        # print(f"You have {remaining_days} days left in the current month.")
        daily_budget = remaining_budget/remaining_days
        print(green_text(f"You can spend ${daily_budget: .2f} per day for the rest of the month to stay within your budget."))
    else:
        print(red_text(f"You have exceeded your budget by ${-remaining_budget: .2f}!"))

def green_text(text):
    return f"\033[92m{text}\033[0m"
def red_text(text):
    return f"\033[91m{text}\033[0m"

if __name__ == "__main__":
    main()