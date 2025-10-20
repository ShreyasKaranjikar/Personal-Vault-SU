import sqlite3
from tabulate import tabulate
from pathlib import Path


relative_path = Path('../Db/secrets.db')
conn = sqlite3.connect(relative_path.resolve())
cursor = conn.cursor()

# Fetch data from a table
cursor.execute("SELECT * FROM secrets")
rows = cursor.fetchall()

# Fetch column names
column_names = [description[0] for description in cursor.description]

# Print table
print(tabulate(rows, headers=column_names, tablefmt="grid"))

# Fetch data from a table
cursor.execute("SELECT * FROM ciphers")
rows = cursor.fetchall()

# Fetch column names
column_names = [description[0] for description in cursor.description]

# Print table
print(tabulate(rows, headers=column_names, tablefmt="grid"))
conn.close()
