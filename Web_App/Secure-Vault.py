import threading
import webview
from app import app  # import your Flask app

def run_flask():
    # Run Flask server in a separate thread
    app.run(host="127.0.0.1", port=5000, debug=False)

if __name__ == "__main__":
    # Start Flask in background thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # Open PyWebView window pointing to local Flask app
    webview.create_window("Secret Vault", "http://127.0.0.1:5000", width=1280, height=720, resizable=True)
    webview.start()
