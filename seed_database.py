import os
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text

load_dotenv()

required_files = [
    "farmers.csv",
    "products.csv",
    "sales.csv",
    "inventory.csv",
    "expenses.csv",
]
for filename in required_files:
    if not os.path.exists(filename):
        raise FileNotFoundError(
            f"Cannot find {filename}. Put all five CSV files in this project folder."
        )

db_url = URL.create(
    "mysql+pymysql",
    username=os.getenv("DB_USER", "root"),
    password=os.getenv("DB_PASSWORD", ""),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "3306")),
    database=os.getenv("DB_NAME", "agribusiness_bi"),
)
engine = create_engine(db_url, connect_args={"ssl":{"check_hostname": False}})

# Create tables by running schema.sql first in MySQL Workbench.
# Clear child tables before parent tables so foreign keys are respected.
with engine.begin() as connection:
    connection.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
    for table in ["sales", "inventory", "expenses", "products", "farmers"]:
        connection.execute(text(f"TRUNCATE TABLE {table}"))
    connection.execute(text("SET FOREIGN_KEY_CHECKS = 1"))

# Import parent tables first, followed by tables that reference them.
import_order = [
    ("farmers.csv", "farmers"),
    ("products.csv", "products"),
    ("sales.csv", "sales"),
    ("inventory.csv", "inventory"),
    ("expenses.csv", "expenses"),
]

for filename, table_name in import_order:
    data = pd.read_csv(filename)
    for column in data.columns:
        if column.endswith("_Date") or column == "Stock_As_Of_Date":
            data[column] = pd.to_datetime(data[column], errors="coerce").dt.date
    data.to_sql(table_name, con=engine, if_exists="append", index=False, chunksize=500)
    print(f"Imported {len(data)} rows into {table_name}")

print("\nAll five datasets have been imported successfully.")
