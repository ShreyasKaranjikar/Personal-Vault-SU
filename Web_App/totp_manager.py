# totp_manager.py - Complete version with secure backups
import pyotp
import qrcode
import sqlite3
import os
import secrets
import json
from pathlib import Path
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64


class SecureBackupManager:
    def __init__(self):
        self.backup_dir = Path("../Backups")
        self.backup_dir.mkdir(exist_ok=True)
        self.key_file = self.backup_dir / "backup_key.enc"

    def generate_backup_key(self, password=None):
        """Generate encryption key - either random or derived from password"""
        if password:
            # Derive key from password
            salt = secrets.token_bytes(16)
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=salt,
                iterations=100000,
            )
            key = base64.urlsafe_b64encode(kdf.derive(password.encode()))

            # Store salt with encrypted key
            key_data = {
                'type': 'password_derived',
                'salt': base64.b64encode(salt).decode(),
                'key': key.decode()
            }
        else:
            # Generate random key
            key = Fernet.generate_key()
            key_data = {
                'type': 'random',
                'key': key.decode()
            }

        # Save the key data
        with open(self.key_file, 'w') as f:
            json.dump(key_data, f)

        self.key_file.chmod(0o600)  # Restrictive permissions
        return key

    def get_backup_key(self, password=None):
        """Retrieve backup encryption key"""
        if not self.key_file.exists():
            return None

        try:
            with open(self.key_file, 'r') as f:
                key_data = json.load(f)

            if key_data['type'] == 'random':
                return key_data['key'].encode()
            elif key_data['type'] == 'password_derived' and password:
                # Re-derive key from password
                salt = base64.b64decode(key_data['salt'])
                kdf = PBKDF2HMAC(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=salt,
                    iterations=100000,
                )
                return base64.urlsafe_b64encode(kdf.derive(password.encode()))
            else:
                return None

        except Exception as e:
            print(f"Error reading backup key: {e}")
            return None

    def encrypt_and_save_backup(self, backup_codes, metadata="", password=None):
        """Encrypt and save backup codes to local file"""
        key = self.get_backup_key(password) or self.generate_backup_key(password)

        if not key:
            raise ValueError("Failed to get or generate backup key")

        fernet = Fernet(key)

        backup_data = {
            'backup_codes': backup_codes,
            'timestamp': self._get_timestamp(),
            'metadata': metadata,
            'type': 'emergency_backup',
            'version': '1.0'
        }

        encrypted_data = fernet.encrypt(json.dumps(backup_data).encode())

        backup_file = self.backup_dir / f"emergency_backup_{self._get_timestamp().replace(':', '-')}.enc"
        with open(backup_file, 'wb') as f:
            f.write(encrypted_data)

        backup_file.chmod(0o600)  # Restrictive permissions

        # Also create a human-readable hint file
        self._create_hint_file(backup_file)

        return backup_file

    def decrypt_backup(self, backup_file_path, password=None):
        """Decrypt backup file and return backup codes"""
        key = self.get_backup_key(password)
        if not key:
            raise ValueError("No backup key found or invalid password")

        fernet = Fernet(key)

        try:
            with open(backup_file_path, 'rb') as f:
                encrypted_data = f.read()

            decrypted_data = fernet.decrypt(encrypted_data)
            backup_data = json.loads(decrypted_data.decode())

            return backup_data['backup_codes']

        except Exception as e:
            raise ValueError(f"Failed to decrypt backup: {e}")

    def list_backup_files(self):
        """List all available backup files"""
        return list(self.backup_dir.glob("emergency_backup_*.enc"))

    def _create_hint_file(self, backup_file):
        """Create a hint file with recovery instructions"""
        hint_content = f"""
        🔐 EMERGENCY BACKUP FILE
        ========================

        File: {backup_file.name}
        Created: {self._get_timestamp()}

        🚨 IMPORTANT:
        - This is an encrypted emergency backup file
        - It contains TOTP backup codes for account recovery
        - Store this file securely
        - Do not modify or delete this file

        💡 RECOVERY:
        - Use the backup recovery tool to decrypt this file
        - You may need a password if one was set during backup

        ⚠️  SECURITY:
        - This file alone cannot be used without the decryption key
        - Keep separate from the main application data
        """

        hint_file = backup_file.with_suffix('.hint.txt')
        with open(hint_file, 'w', encoding='utf-8') as f:
            f.write(hint_content)

        hint_file.chmod(0o600)

    def _get_timestamp(self):
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


class TOTPManager:
    def __init__(self):
        relative_path = Path("../Db/secrets.db")
        db_location = relative_path.resolve()
        self.conn = sqlite3.connect(db_location)
        self.backup_mgr = SecureBackupManager()
        self.setup_table()

    def setup_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS totp_secret (
            id INTEGER PRIMARY KEY,
            secret TEXT NOT NULL,
            is_setup BOOLEAN DEFAULT FALSE,
            setup_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS totp_backup (
            id INTEGER PRIMARY KEY,
            codes TEXT NOT NULL,
            created_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        self.conn.commit()

    def is_setup(self):
        """Check if TOTP is already setup"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT is_setup FROM totp_secret LIMIT 1")
        result = cursor.fetchone()
        return result and result[0]

    def generate_secret(self):
        """Generate a random TOTP secret"""
        secret = pyotp.random_base32()

        cursor = self.conn.cursor()
        # Clear any existing secrets
        cursor.execute("DELETE FROM totp_secret")
        cursor.execute("INSERT INTO totp_secret (secret, is_setup) VALUES (?, ?)", (secret, False))
        self.conn.commit()

        return secret

    def get_secret(self):
        """Get the current TOTP secret"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT secret FROM totp_secret LIMIT 1")
        result = cursor.fetchone()
        return result[0] if result else None

    def mark_setup_complete(self):
        """Mark TOTP setup as complete after first successful verification"""
        cursor = self.conn.cursor()
        cursor.execute("UPDATE totp_secret SET is_setup = TRUE")
        self.conn.commit()

    def generate_qr_code(self, secret, username="Secret Vault"):
        """Generate QR code for Google Authenticator"""
        totp = pyotp.TOTP(secret)
        uri = totp.provisioning_uri(name=username, issuer_name="Secret Vault")

        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(uri)
        qr.make(fit=True)

        # Ensure static directory exists
        static_dir = Path("static")
        static_dir.mkdir(exist_ok=True)

        img = qr.make_image(fill_color="#2d9fff", back_color="#0f1418")
        qr_path = static_dir / "qr_code.png"
        img.save(qr_path)
        return uri

    def verify_code(self, code):
        """Verify TOTP code"""
        secret = self.get_secret()
        if not secret:
            return False

        totp = pyotp.TOTP(secret)

        # Allow some time drift (forward and backward)
        return totp.verify(code, valid_window=1)

    def generate_backup_codes(self):
        """Generate 8 backup codes"""
        return [str(secrets.randbelow(1000000)).zfill(6) for _ in range(8)]

    def store_backup_codes(self, backup_codes):
        """Store backup codes in database"""
        backup_codes_str = ','.join(backup_codes)
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM totp_backup")  # Clear existing
        cursor.execute("INSERT INTO totp_backup (codes) VALUES (?)", (backup_codes_str,))
        self.conn.commit()

    def verify_backup_code(self, code):
        """Verify if the code is a valid backup code"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT codes FROM totp_backup LIMIT 1")
        result = cursor.fetchone()

        if result:
            backup_codes = result[0].split(',')
            if code in backup_codes:
                # Remove used backup code
                backup_codes.remove(code)
                cursor.execute("UPDATE totp_backup SET codes = ?", (','.join(backup_codes),))
                self.conn.commit()
                print(f"✅ Used backup code. {len(backup_codes)} codes remaining.")
                return True
        return False

    def get_remaining_backup_codes(self):
        """Get count of remaining backup codes"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT codes FROM totp_backup LIMIT 1")
        result = cursor.fetchone()
        if result:
            return len(result[0].split(','))
        return 0

    def secure_setup(self, use_password=False):
        """Complete secure TOTP setup with encrypted backup"""
        print("🔐 Starting secure TOTP setup...")

        # Generate TOTP secret
        secret = self.generate_secret()

        # Generate backup codes
        backup_codes = self.generate_backup_codes()

        # Store backup codes in database
        self.store_backup_codes(backup_codes)

        # Get backup password if requested
        password = None
        if use_password:
            password = input("🔒 Set backup encryption password: ")
            if not password:
                print("⚠️  No password set, using random key encryption")

        # Create encrypted backup
        try:
            backup_file = self.backup_mgr.encrypt_and_save_backup(
                backup_codes,
                "TOTP Emergency Backup",
                password
            )
            backup_success = True
        except Exception as e:
            print(f"❌ Backup creation failed: {e}")
            backup_success = False
            backup_file = None

        # Generate QR code
        self.generate_qr_code(secret)

        # Display setup summary
        self._display_setup_summary(backup_codes, backup_file, backup_success, bool(password))

        return secret

    def _display_setup_summary(self, backup_codes, backup_file, backup_success, has_password):
        """Display setup completion summary"""
        print("\n" + "=" * 70)
        print("🔐 SECURE TOTP SETUP COMPLETE")
        print("=" * 70)
        print("📱 Scan the QR code (static/qr_code.png) with Google Authenticator")
        print("")

        if backup_success and backup_file:
            print("💾 ENCRYPTED BACKUP CREATED:")
            print(f"   File: {backup_file.name}")
            print(f"   Location: {backup_file.parent}/")
            print(f"   Protection: {'Password' if has_password else 'Key-file'}")
            print("")
        else:
            print("⚠️  BACKUP CREATION FAILED - Codes stored in database only")
            print("")

        print("🚨 EMERGENCY BACKUP CODES (Save these securely):")
        for i, code in enumerate(backup_codes, 1):
            print(f"   {i}. {code}")
        print("")

        print("🔒 SECURITY INSTRUCTIONS:")
        print("   1. Scan QR code with Google Authenticator app")
        if backup_success:
            print("   2. Backup file is encrypted and secure")
            print("   3. Store backup file in a safe location")
        print("   4. Save backup codes in a password manager or secure location")
        if has_password:
            print("   5. Remember your backup password for recovery")
        print("   6. Delete this terminal output after saving codes")
        print("")

        print("🛠️  RECOVERY OPTIONS:")
        print("   - Use backup codes during login")
        if backup_success:
            print("   - Run: python totp_manager.py --recover-backup")
        print("   - Run: python totp_manager.py --emergency-reset (deletes TOTP)")
        print("=" * 70)

    def close(self):
        """Close database connection"""
        self.conn.close()


# Emergency recovery functions
def backup_recovery_tool():
    """Command-line tool for recovering backup codes from encrypted files"""
    print("🔐 EMERGENCY BACKUP RECOVERY")
    print("=" * 40)

    backup_mgr = SecureBackupManager()
    backup_files = backup_mgr.list_backup_files()

    if not backup_files:
        print("❌ No backup files found in ../Backups/")
        return

    print("Available backup files:")
    for i, file in enumerate(backup_files, 1):
        print(f"  {i}. {file.name}")

    try:
        choice = int(input("\nSelect backup file to recover (number): ")) - 1
        selected_file = backup_files[choice]

        # Try without password first
        password = None
        try:
            backup_codes = backup_mgr.decrypt_backup(selected_file)
            print("✅ Decrypted without password")
        except ValueError:
            # If failed, ask for password
            print("🔒 This backup requires a password")
            password = input("Enter backup password: ")
            backup_codes = backup_mgr.decrypt_backup(selected_file, password)

        print("\n✅ BACKUP CODES RECOVERED:")
        print("=" * 30)
        for i, code in enumerate(backup_codes, 1):
            print(f"  {i}. {code}")
        print("=" * 30)
        print(f"\n💡 {len(backup_codes)} codes recovered. Use these for emergency TOTP recovery")

    except (ValueError, IndexError) as e:
        print(f"❌ Error: {e}")


def emergency_reset():
    """Emergency reset - delete TOTP setup"""
    print("🚨 EMERGENCY TOTP RESET")
    print("=" * 40)
    confirm = input("This will DELETE TOTP setup. Continue? (yes/no): ")

    if confirm.lower() == 'yes':
        # Delete QR code
        qr_path = Path("static/qr_code.png")
        if qr_path.exists():
            qr_path.unlink()
            print("✅ QR code deleted")

        # Reset database
        totp_mgr = TOTPManager()
        cursor = totp_mgr.conn.cursor()
        cursor.execute("DELETE FROM totp_secret")
        cursor.execute("DELETE FROM totp_backup")
        totp_mgr.conn.commit()
        totp_mgr.close()

        print("✅ TOTP setup reset complete")
        print("💡 Run setup again to configure new TOTP")
    else:
        print("❌ Reset cancelled")


def main():
    """Main command-line interface"""
    import sys

    if len(sys.argv) > 1:
        if sys.argv[1] == "--recover-backup":
            backup_recovery_tool()
        elif sys.argv[1] == "--emergency-reset":
            emergency_reset()
        elif sys.argv[1] == "--help":
            print("TOTP Manager Commands:")
            print("  python totp_manager.py                    - Secure setup")
            print("  python totp_manager.py --recover-backup   - Recover from backup")
            print("  python totp_manager.py --emergency-reset  - Reset TOTP (DANGEROUS)")
            print("  python totp_manager.py --help             - This help")
        else:
            print("❌ Unknown command. Use --help for usage.")
    else:
        # Normal secure setup
        print("🔐 SECURE TOTP SETUP")
        print("Choose backup encryption method:")
        print("1. Password-protected backup (recommended)")
        print("2. Key-file backup (no password to remember)")

        choice = input("Select (1-2): ").strip()
        use_password = (choice == "1")

        totp_mgr = TOTPManager()

        if totp_mgr.is_setup():
            print("⚠️  TOTP is already setup. Use --emergency-reset to reset.")
        else:
            totp_mgr.secure_setup(use_password=use_password)

        totp_mgr.close()


if __name__ == "__main__":
    main()