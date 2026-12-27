"""One-command Docker startup. Generates a local password if needed."""
from pathlib import Path
import secrets
import subprocess
import os

os.chdir(Path(__file__).resolve().parent)
env = Path(".env")
if not env.exists():
    env.write_text("POSTGRES_PASSWORD=" + secrets.token_hex(24) + "\n", encoding="ascii")
subprocess.run(["docker", "compose", "--profile", "full", "up", "--build", "-d"], check=True)
print("Open http://127.0.0.1:8000/ after initialization. Follow logs with docker compose logs -f app")
