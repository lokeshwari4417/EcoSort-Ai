"""Start the EcoSort AI web application server."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import app
from backend.config import DEBUG, HOST, PORT

if __name__ == "__main__":
    print(f"Starting EcoSort AI at http://{HOST}:{PORT}")
    app.run(host=HOST, port=PORT, debug=DEBUG)
