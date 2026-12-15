AGRIBUSINESS BI SYSTEM — START HERE

PROJECT FILES
- app.py: Streamlit dashboard application
- schema.sql: Creates the MySQL database and five related tables
- seed_database.py: Imports the five CSV datasets into MySQL
- requirements.txt: Python packages needed
- .env.example: Database connection settings template

DATA FILES REQUIRED
Copy these five CSV files into this same project folder:
1. farmers_1000_records.csv
2. products.csv
3. sales.csv
4. inventory.csv
5. expenses.csv

SETUP ON WINDOWS / VS CODE

1. Open the project folder in VS Code.
2. Open Terminal > New Terminal.
3. Create a virtual environment:
   python -m venv .venv

4. Activate it in PowerShell:
   .venv\Scripts\Activate.ps1

   If PowerShell blocks activation, use Command Prompt terminal and run:
   .venv\Scripts\activate.bat

   Or install packages without activating:
   .venv\Scripts\python.exe -m pip install -r requirements.txt

5. Install packages:
   pip install -r requirements.txt

6. In MySQL Workbench, open schema.sql and execute the whole script.
   Confirm the AgribusinessDB database and five tables are created.

7. Copy .env.example to a new file named .env.
   Enter your actual MySQL password after DB_PASSWORD=.
   Do not share your .env file or password.

8. Copy all five CSV files into this project folder.

9. Import the CSV data:
   python seed_database.py

10. Start the dashboard:
    streamlit run app.py

IMPORTANT
- MySQL Workbench is the graphical client. A running MySQL Server is also required.
- Run seed_database.py again only if you intend to clear and reload all five tables;
  it truncates existing project data before importing.
- The sales, product, inventory and expense data supplied for this project are
  synthetic/sample data, not actual business transactions.
- Monetary values are in Ghana cedis (GHS).
