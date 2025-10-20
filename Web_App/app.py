import os
import sqlite3
from totp_manager import TOTPManager
from flask import Flask, render_template, jsonify, request, session, redirect
from cryptography.fernet import Fernet, InvalidToken
from pathlib import Path
from datetime import datetime
from secret_manager import get_or_create_secret_key

# Import your CipherCreator and DbOprtn
from cipher_creation import CipherCreator
from DbOprtn import DbOprtn

# ---------- CONFIG ----------
relative_path = Path(f"../Db/")
db_location = relative_path.resolve()
DATABASE_PATH = os.path.join(db_location, "secrets.db")
DATABASE_NAME = "secrets.db"
HOST = "127.0.0.1"
PORT = 5000
# ----------------------------

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = get_or_create_secret_key()


def get_db():
    """Get database connection using DbOprtn"""
    return DbOprtn(DATABASE_NAME)


def get_fernet_from_cipher_table():
    """
    Use your CipherCreator to get the stored cipher key.
    It should return a key that Fernet accepts (base64 urlsafe 32-byte).
    """
    cc = CipherCreator()
    cipher_key = cc.get_cipher_from_table()
    # if cipher_key is str, ensure bytes
    if isinstance(cipher_key, str):
        cipher_key = cipher_key.encode()
    return Fernet(cipher_key)


@app.route('/')
def index():
    # Check if user is authenticated
    if not session.get('totp_authenticated'):
        return redirect('/totp_login')
    return render_template('index.html')


@app.route('/totp_login')
def totp_login():
    # If already authenticated, redirect to main app
    if session.get('totp_authenticated'):
        return redirect('/')
    return render_template('totp_login.html')


@app.route('/api/totp_status')
def totp_status():
    totp_mgr = TOTPManager()
    is_setup = totp_mgr.is_setup()
    totp_mgr.close()
    return jsonify({'is_setup': is_setup})


@app.route('/api/verify_totp', methods=['POST'])
def verify_totp():
    try:
        data = request.get_json()
        code = data.get('code', '').strip()

        totp_mgr = TOTPManager()

        # First try regular TOTP verification
        if totp_mgr.verify_code(code):
            # Success - mark setup complete if needed
            if not totp_mgr.is_setup():
                totp_mgr.mark_setup_complete()
                # Delete QR code after successful setup
                qr_path = Path("static/qr_code.png")
                if qr_path.exists():
                    qr_path.unlink()

            session['totp_authenticated'] = True
            totp_mgr.close()
            return jsonify({'success': True})

        # If TOTP failed, check if it's a backup code
        if totp_mgr.verify_backup_code(code):
            session['totp_authenticated'] = True
            totp_mgr.close()
            return jsonify({'success': True, 'message': 'Emergency backup code used'})

        totp_mgr.close()
        return jsonify({'success': False, 'error': 'Invalid code'})

    except Exception as e:
        print(f"TOTP verification error: {e}")
        return jsonify({'success': False, 'error': 'Verification error'})


@app.route('/logout')
def logout():
    session.pop('totp_authenticated', None)
    return redirect('/totp_login')


@app.route("/api/list")
def api_list():
    try:
        db = get_db()
        entries = db.list_entries()  # Uses the preserved original functionality
        db.commit_n_close()
        return jsonify({"entries": entries})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/get/<int:entry_id>")
def api_get(entry_id):
    # fetch metadata and secret - PRESERVES ORIGINAL LOGIC
    try:
        db = get_db()

        # Get metadata using the preserved functionality
        meta = db.get_secret_metadata(entry_id)
        if not meta:
            db.commit_n_close()
            return jsonify({"error": "Not found"}), 404

        secret_blob = db.fetch_secret_blob(entry_id)
        if secret_blob is None:
            db.commit_n_close()
            return jsonify({"error": "Secret blob not found"}), 500

        # decrypt using cipher from cipher table
        try:
            f = get_fernet_from_cipher_table()
            plaintext = f.decrypt(secret_blob)
            try:
                password = plaintext.decode("utf-8")
            except Exception:
                import base64
                password = base64.b64encode(plaintext).decode()
        except InvalidToken:
            db.commit_n_close()
            return jsonify({"error": "Decryption failed - invalid token or wrong key"}), 400
        except Exception as e:
            db.commit_n_close()
            return jsonify({"error": "Decryption error: " + str(e)}), 500

        db.commit_n_close()

        # return metadata + decrypted secret
        meta["password"] = password
        return jsonify({"entry": meta})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/create", methods=["POST"])
def api_create():
    try:
        data = request.get_json()

        if not data:
            return jsonify({"success": False, "error": "No data received"}), 400

        required_fields = ["app_name", "password"]
        for field in required_fields:
            if not data.get(field):
                return jsonify({"success": False, "error": f"Missing required field: {field}"}), 400

        # Encrypt the password
        f = get_fernet_from_cipher_table()
        encrypted_password = f.encrypt(data["password"].encode())

        # Prepare data for DbOprtn
        secret_data = {
            "app_name": data["app_name"],
            "secret": encrypted_password
        }

        # Add optional fields
        optional_fields = ["username", "website", "category", "notes"]
        for field in optional_fields:
            if data.get(field):
                secret_data[field] = data[field]

        # Use DbOprtn to insert
        db = get_db()
        new_id = db.insert_secret(secret_data)
        db.commit_n_close()

        return jsonify({"success": True, "id": new_id})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/update/<int:entry_id>", methods=["PUT"])
def api_update(entry_id):
    try:
        data = request.get_json()

        if not data.get("app_name"):
            return jsonify({"success": False, "error": "App name is required"}), 400

        # Prepare update data
        update_data = {
            "app_name": data["app_name"]
        }

        # Add optional fields
        optional_fields = ["username", "website", "category", "notes"]
        for field in optional_fields:
            if field in data:
                update_data[field] = data[field]

        # Handle password update if provided
        if data.get("password"):
            f = get_fernet_from_cipher_table()
            encrypted_password = f.encrypt(data["password"].encode())
            update_data["secret"] = encrypted_password

        # Use DbOprtn to update
        db = get_db()
        success = db.update_secret(entry_id, update_data)
        db.commit_n_close()

        if success:
            return jsonify({"success": True})
        else:
            return jsonify({"success": False, "error": "Entry not found"}), 404

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/delete/<int:entry_id>", methods=["DELETE"])
def api_delete(entry_id):
    try:
        db = get_db()
        success = db.delete_secret(entry_id)
        db.commit_n_close()

        if success:
            return jsonify({"success": True, "message": "Entry deleted successfully"})
        else:
            return jsonify({"success": False, "error": "Entry not found"}), 404

    except Exception as e:
        print(f"Error deleting entry: {e}")
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/db_health')
def db_health_page():
    """DB Health Check Page"""
    if not session.get('totp_authenticated'):
        return redirect('/totp_login')
    return render_template('db_health.html')


@app.route("/api/database/health")
def api_database_health():
    """Get database health statistics - PROPERLY FIXED"""
    try:
        db = get_db()
        stats = db.get_database_stats()
        db.commit_n_close()

        total_entries = stats['total_entries']

        # Handle empty database
        if total_entries == 0:
            health_info = {
                'total_entries': 0,
                'database_size_mb': round(stats['database_size_bytes'] / (1024 * 1024), 2),
                'id_efficiency_percent': 100.0,
                'id_range': '0 - 0',
                'health_status': 'Excellent',
                'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'total_allocated': 0,
                'gaps_count': 0
            }
            return jsonify({"health": health_info})

        # PROPER calculation: efficiency based on total IDs ever allocated
        # If max_id is 10, that means 10 IDs have been used (1-10)
        total_allocated = stats['total_ids_allocated']

        # Efficiency = (current entries / total IDs ever allocated) * 100
        if total_allocated > 0:
            efficiency = (total_entries / total_allocated * 100)
        else:
            efficiency = 100.0

        # Calculate number of deleted/missing entries
        gaps_count = total_allocated - total_entries

        # Determine health status based on efficiency
        if efficiency > 75:
            health_status = 'Excellent'
        elif efficiency > 50:
            health_status = 'Good'
        elif efficiency > 25:
            health_status = 'Fair'
        else:
            health_status = 'Poor'

        health_info = {
            'total_entries': total_entries,
            'database_size_mb': round(stats['database_size_bytes'] / (1024 * 1024), 2),
            'id_efficiency_percent': round(efficiency, 1),
            'id_range': f"{stats['min_id']} - {stats['max_id']}",
            'health_status': health_status,
            'last_updated': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'total_allocated': total_allocated,
            'gaps_count': gaps_count
        }

        return jsonify({"health": health_info})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/database/optimize", methods=["POST"])
def api_database_optimize():
    """Optimize database (run occasionally)"""
    try:
        db = get_db()
        db.vacuum_database()
        db.commit_n_close()
        return jsonify({"success": True, "message": "Database optimized successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/database/repair", methods=["POST"])
def api_database_repair():
    """Attempt to repair database inconsistencies"""
    try:
        db = get_db()
        repair_results = db.repair_database()
        db.commit_n_close()

        return jsonify({
            "success": True,
            "message": "Database repair completed",
            "results": repair_results
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/database/backup", methods=["POST"])
def api_database_backup():
    """Create a database backup"""
    try:
        db = get_db()
        backup_result = db.backup_database()
        db.commit_n_close()

        if backup_result['success']:
            return jsonify({
                "success": True,
                "message": "Backup created successfully",
                "backup_path": backup_result['backup_path'],
                "backup_size": backup_result['backup_size']
            })
        else:
            return jsonify({"success": False, "error": backup_result['error']}), 500

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route("/api/database/reset_sequence", methods=["POST"])
def api_database_reset_sequence():
    """Manually reset database sequence"""
    try:
        db = get_db()
        # Force sequence reset
        cursor = db.execute_query("DELETE FROM sqlite_sequence WHERE name='secrets'")
        cursor.close()
        db.commit_n_close()
        return jsonify({"success": True, "message": "Database sequence reset successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=False)