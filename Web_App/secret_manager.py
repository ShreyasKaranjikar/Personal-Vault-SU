# secret_manager.py
import os
import secrets
from pathlib import Path


def get_or_create_secret_key():
    secret_file = Path("../Db/secret_key.txt")

    if secret_file.exists():
        # Read existing key
        with open(secret_file, 'r') as f:
            return f.read().strip()
    else:
        # Generate new key
        secret_key = secrets.token_urlsafe(32)
        secret_file.parent.mkdir(exist_ok=True)
        with open(secret_file, 'w') as f:
            f.write(secret_key)
        # Set restrictive permissions
        secret_file.chmod(0o600)
        return secret_key