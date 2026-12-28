"""Location of the single .env file at the repository root."""

from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
