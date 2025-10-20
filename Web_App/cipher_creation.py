import sqlite3
from cryptography.fernet import Fernet
from pathlib import Path

class CipherCreator:
    def __init__(self):
        relative_path = Path("../Db/ciphers.db")
        db_location = relative_path.resolve()
        self.conn = sqlite3.connect(db_location)

    def get_query_executor(self):
        return self.conn.cursor()

    def create_table(self):
        query_executor = self.get_query_executor()
        query_executor.execute('''CREATE TABLE IF NOT EXISTS ciphers (id INTEGER PRIMARY KEY, cipher TEXT)''')
        query_executor.execute('''CREATE TABLE IF NOT EXISTS cipher_generated (is_generated TEXT)''')
        query_executor.close()

    def generate_cipher(self):
        query_executor = self.get_query_executor()
        key = Fernet.generate_key()
        query_executor.execute("INSERT INTO cipher_generated (is_generated) VALUES (?)",('Yes',))
        query_executor.close()
        return key.decode()

    def insert_cipher_into_table(self,cipher):
        query_executor = self.get_query_executor()
        query_executor.execute("INSERT INTO ciphers (cipher) VALUES (?)", (str(cipher),))
        query_executor.close()

    def commit_n_close(self):
        self.conn.commit()
        self.conn.close()

    def get_cipher_from_table(self):
        query_executer = self.get_query_executor()
        query_executer.execute("""SELECT cipher FROM ciphers""")
        row_data = query_executer.fetchall()
        return row_data[0][0].encode()

    def get_cipher_status_from_table(self):
        query_executer = self.get_query_executor()
        query_executer.execute("""SELECT is_generated FROM cipher_generated""")
        row_data = query_executer.fetchall()
        return row_data


    def one_time_execution(self):
        #This is a necessary step as directly executing select query on SQLLite3 database returns SQLLite object
        generated_status = self.get_cipher_status_from_table()
        if generated_status:
            generated = str(generated_status[0][0])
        else:
            generated = ""

        if generated == 'Yes':
            print("Cipher already generated")
        else:
            cipher = self.generate_cipher()
            self.insert_cipher_into_table(cipher)

# --- Main ---
if __name__ == "__main__":
    cipher_creator = CipherCreator()
    cipher_creator.create_table()
    cipher_creator.one_time_execution()
    cipher_creator.commit_n_close()