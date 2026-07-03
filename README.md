# 💹 BudgetWise - AI-Powered Expense Tracker

An intelligent, web-based expense tracking and budgeting dashboard built with Streamlit. BudgetWise helps you manage your finances effectively with AI-powered insights, visual analytics, and smart budget recommendations.

## 🌟 Features

### 📤 File Upload Mode
- **Import Expenses**: Upload expenses from CSV or Excel files (.csv, .xlsx, .xls)
- **Flexible Column Mapping**: Automatically detect or manually select amount and category columns
- **Smart Parsing**: Automatically converts currency formats and handles data inconsistencies

### ✏️ Manual Input Mode
- **Easy Entry**: Input expenses one at a time with date, category, and amount
- **Pre-defined Categories**: Choose from Food, Transport, Entertainment, Healthcare, Utilities, Rent, Shopping, Miscellaneous
- **Edit & Delete**: Manage your expense list with inline editing and deletion features
- **Download Results**: Export your manually entered expenses to CSV

### 🤖 AI-Powered Insights
- **Smart Analysis**: Google Gemini analyzes your spending patterns and budget usage
- **Actionable Recommendations**: Get specific suggestions on where to cut back
- **Professional Reports**: Generate formatted financial reports with key takeaways

### 📊 Visual Analytics
- **Bar Charts**: View spending by category in an easy-to-read horizontal bar chart
- **Pie Charts**: See expense distribution percentages
- **Download Charts**: Export visualizations as PNG images

### 💰 Budget Management
- **Budget Tracking**: Set monthly budget and track actual spending
- **Remaining Budget**: See how much money you have left
- **Daily Budget**: Calculate recommended daily spending for the rest of the month
- **Budget Alerts**: Get warnings when you exceed your budget

### 🎨 Premium UI
- **Dark Theme**: Eye-friendly dark interface with gradient backgrounds
- **Modern Design**: Glassmorphism effects, smooth transitions, and glow animations
- **Responsive Layout**: Works seamlessly on desktop and tablet screens

## 📋 Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- Google API Key (for AI-powered reports)

## 🚀 Installation

1. **Clone the repository**:
   ```bash
   cd expense-tracker
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up Google API Key**:
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project
   - Enable the Google Generative AI API
   - Create an API key
   - Create a `.streamlit/secrets.toml` file in your project root:
     ```toml
     GOOGLE_API_KEY = "your_api_key_here"
     ```

## 🎯 How to Use

### Running the Application

```bash
streamlit run app.py
```

The app will open in your default browser at `http://localhost:8501`

### Upload Mode

1. **Enter Budget**: Input your monthly budget amount
2. **Upload File**: Select a CSV or Excel file containing your expenses
3. **Map Columns**: Select which columns contain the amount and category
4. **Calculate**: Click "Calculate Expenses" to process
5. **View Results**: See summary, charts, and AI-generated report

### Manual Input Mode

1. **Enable Manual Mode**: Toggle "Manually input expenses"
2. **Enter Budget**: Input your monthly budget amount
3. **Add Expenses**: Fill in the form with date, category, and amount
4. **View Table**: See all entered expenses in an editable table
5. **Delete Expenses**: Check boxes next to expenses you want to remove
6. **Calculate**: Click "Calculate Expenses" to view analysis
7. **Generate Report**: Get AI insights on your spending (optional)
8. **Export Data**: Download your expense table as CSV

## 📊 Understanding the Dashboard

### Expense Summary
- **Total Expenses**: Total amount spent across all categories
- **Budget**: Your set monthly budget
- **Remaining Budget**: Money left for the month (or overspend amount)
- **Daily Budget**: Recommended daily spending for remaining days

### AI Report
- **Spending Analysis**: Overview of where your money is going
- **Cost-Cutting Areas**: Specific suggestions to reduce expenses
- **Budget Strategies**: Tips to stay within budget

### Visualizations
- **Bar Chart**: Horizontal view of spending by category for easy comparison
- **Pie Chart**: Percentage breakdown of how your budget is distributed

## 💾 Supported File Formats

- **CSV** (.csv): Comma-separated values
- **Excel** (.xlsx, .xls): Microsoft Excel spreadsheets

**File Requirements**: Your file must have columns for expense amounts and categories.

## 📁 Project Structure

```
expense-tracker/
├── app.py                    # Main Streamlit application
├── expense_tracker.py        # CLI version (original)
├── expense.py               # Expense class definition
├── expenses.csv             # Sample expense data
├── requirements.txt         # Python dependencies
├── .streamlit/
│   └── secrets.toml        # Google API key (create this)
├── README.md               # This file
└── LICENSE
```

## 🛠️ Technologies Used

- **Streamlit**: Web framework for data applications
- **Pandas**: Data manipulation and analysis
- **Matplotlib**: Data visualization
- **LangChain**: LLM integration
- **Google Generative AI**: AI-powered insights using Gemini
- **Python**: Core programming language

## 📦 Dependencies

```
streamlit>=1.28.0
pandas>=1.5.0
matplotlib>=3.7.0
langchain-google-genai>=0.0.1
google-generativeai>=0.3.0
openpyxl>=3.0.0
```

## ⚙️ Configuration

### Environment Variables

Create a `.streamlit/config.toml` file to customize settings (optional):

```toml
[theme]
primaryColor = "#2563EB"
backgroundColor = "#030712"
secondaryBackgroundColor = "#1E293B"
textColor = "#F9FAFB"
font = "sans serif"
```

### Google API Key

The app uses Google Gemini 2.5 Flash for AI reports. Ensure your API key has:
- Generative Language API enabled
- Appropriate quota limits set

## 🎓 Example Workflow

1. Set your monthly budget to $5000
2. Upload your expenses CSV file with purchases for the month
3. The app calculates total spending: $3,200
4. Remaining budget displayed: $1,800
5. Daily budget calculated: $58.06/day for remaining days
6. Generate AI report: "You're spending 40% on food - consider meal planning to reduce costs"
7. Download pie chart showing category breakdown
8. Export results for record-keeping

## 🐛 Troubleshooting

### "GOOGLE_API_KEY not found"
- Ensure `.streamlit/secrets.toml` exists with your API key
- Restart the Streamlit app after creating the file

### Charts not displaying
- Check that your data has valid numeric values
- Ensure categories are properly filled in your upload

### File upload issues
- Verify column names don't have leading/trailing spaces
- Ensure numeric columns don't contain non-numeric characters

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Feel free to:
- Report bugs
- Suggest new features
- Improve documentation
- Submit pull requests

## 📧 Support

For issues or questions, please open an issue in the repository.

---

**Made with ❤️ for smarter budgeting**
