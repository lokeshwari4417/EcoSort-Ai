"""Setup script to verify environment and install dependencies."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    req_file = ROOT / "requirements.txt"
    print(f"Installing dependencies from {req_file} ...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", str(req_file)])
    print("Environment setup complete.")


if __name__ == "__main__":
    main()
