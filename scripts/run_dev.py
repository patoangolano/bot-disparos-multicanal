import os
import sys
import subprocess
from pathlib import Path


def main():
    project_root = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    python = sys.executable

    server_cmd = [python, "-m", "uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"]
    worker_cmd = [python, "-m", "app.worker"]

    server = subprocess.Popen(server_cmd, cwd=project_root, env=env)
    worker = subprocess.Popen(worker_cmd, cwd=project_root, env=env)

    try:
        server.wait()
    except KeyboardInterrupt:
        pass
    finally:
        worker.terminate()
        server.terminate()
        try:
            worker.wait(timeout=5)
        except subprocess.TimeoutExpired:
            worker.kill()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()


if __name__ == "__main__":
    main()
