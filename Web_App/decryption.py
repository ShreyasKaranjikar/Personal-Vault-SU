from DbOprtn import DbOprtn
from cipher_creation import CipherCreator
from cryptography.fernet import Fernet

class Decryptor(CipherCreator):
    def __init__(self):
        super().__init__()
        cipher_key = self.get_cipher_from_table()
        self.cipher = Fernet(cipher_key)

    def decrypt_the_secret(self,secret):
        decrypted = self.cipher.decrypt(secret)
        return decrypted.decode()

    def get_decrypted_secret_frm_db(self):
        db_obj = DbOprtn("secrets.db")
        secret = db_obj.get_data_frm_table("secrets","secret")[0][0]
        return self.decrypt_the_secret(secret)

class Decrypt():
    def __init__(self):
        self.__full_obj = Decryptor()

    def get_decrypted_secret_frm_db(self):
        return self.__full_obj.get_decrypted_secret_frm_db()

if __name__ == '__main__':
    decryptor = Decryptor()
    decryptor.get_decrypted_secret_frm_db()
