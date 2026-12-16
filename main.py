"""Unified entry point for DermaAI.

Allows developers and beginners to start the FastAPI backend, launch the
Streamlit frontend, or verify the local Python environment from one command:

    python main.py check
    python main.py backend
    python main.py frontend
"""

import argparse
import importlib
import subprocess
import sys
from pathlib import Path

from utils.config import get_settings


PROJECT_ROOT = Path(__file__).resolve().parent


def check_environment() -> int:
    """Verify that core DermaAI packages and folders are available."""
    settings = get_settings()
    print(f"=== {settings.app_name} ({settings.app_version}) Environment Check ===")

    required_modules = [
        "fastapi",
        "uvicorn",
        "streamlit",
        "sqlalchemy",
        "numpy",
        "pandas",
        "sklearn",
        "matplotlib",
        "seaborn",
        "torch",
        "torchvision",
        "cv2",
        "PIL",
        "httpx",
        "pytest",
    ]

    missing: list[str] = []
    for module_name in required_modules:
        try:
            importlib.import_module(module_name)
            print(f"  [OK] {module_name}")
        except ImportError:
            print(f"  [MISSING] {module_name}")
            missing.append(module_name)

    try:
        import torch

        cuda_available = torch.cuda.is_available()
        device_info = torch.cuda.get_device_name(0) if cuda_available else "CPU only"
        print(f"\nPyTorch version: {torch.__version__} | CUDA available: {cuda_available} ({device_info})")
    except ImportError:
        pass

    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        return 1

    print("\nAll Phase 1 core packages are installed.")
    return 0


def run_backend() -> int:
    """Start the FastAPI backend server with Uvicorn."""
    settings = get_settings()
    command = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.app:app",
        "--host",
        settings.backend_host,
        "--port",
        str(settings.backend_port),
        "--reload",
    ]
    return subprocess.call(command, cwd=str(PROJECT_ROOT))


def run_frontend() -> int:
    """Start the Streamlit frontend application."""
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(PROJECT_ROOT / "frontend" / "app.py"),
    ]
    return subprocess.call(command, cwd=str(PROJECT_ROOT))


def parse_args() -> argparse.Namespace:
    """Parse CLI subcommands for DermaAI."""
    parser = argparse.ArgumentParser(
        description="DermaAI launcher for backend, frontend, and environment checks."
    )
    parser.add_argument(
        "command",
        choices=["check", "backend", "frontend"],
        help="Action to run: 'check', 'backend', or 'frontend'.",
    )
    return parser.parse_args()


def main() -> int:
    """Dispatch the requested CLI subcommand."""
    args = parse_args()
    if args.command == "check":
        return check_environment()
    if args.command == "backend":
        return run_backend()
    if args.command == "frontend":
        return run_frontend()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
