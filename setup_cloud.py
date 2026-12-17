import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

conn = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
user=os.getenv("DB_USER"),
password=os.getenv("DB_PASSWORD"),
ssl_verify_cert=False,
ssl_verify_identity=False,
)
cursor = conn.cursor()

with open("schema.sql", "r", encoding="utf-8") as f:
    sql = f.read()

    for statement in sql.split(";"):
        statement = statement.strip()
        if statement:
            cursor.execute(statement)

conn.commit()
cursor.execute("USE agribusiness_bi")
cursor.execute("SHOW TABLES")
print("Tables created:")
for row in cursor.fetchall():
    print("-", row[0])

cursor.close()
conn.close()
print("Done")