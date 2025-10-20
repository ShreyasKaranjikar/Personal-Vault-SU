import sqlite3
from pathlib import Path

# Connect to your database
relative_path = Path('../Db/secrets.db')

conn = sqlite3.connect(relative_path.resolve())
cursor = conn.cursor()

# Drop the table (careful — this removes all data too!)
#cursor.execute("DROP TABLE IF EXISTS ciphers")
#cursor.execute("DROP TABLE IF EXISTS cipher_generated")
cursor.execute("DROP TABLE IF EXISTS secrets")
conn.commit()

print("🗑️ Tables has been deleted.")

# Close the connection
conn.close()
