import json
import os
from pathlib import Path
from typing import Any


# Root directory: factwise-python/
BASE_DIR = Path(__file__).resolve().parent.parent

# Local JSON database directory
DB_DIR = BASE_DIR / "db"


def ensure_db_dir() -> None:
    """Create the database directory if it does not exist."""

    DB_DIR.mkdir(parents=True, exist_ok=True)


def get_db_file(filename: str) -> Path:
    """Return the full path of a JSON file inside the database directory."""

    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("Invalid database filename.")

    if Path(filename).name != filename or filename in (".", ".."):
        raise ValueError("Invalid database filename.")

    if not filename.lower().endswith(".json"):
        raise ValueError("Database files must have a .json extension.")

    ensure_db_dir()

    return DB_DIR / filename


def _reject_constant(value: str):
    """Reject non-standard JSON constants."""

    raise ValueError(f"Invalid JSON constant: {value}")


def read_json(filename: str, default: Any) -> Any:
    """
    Read JSON data from the database.

    If the file does not exist, create it using the default value.
    """

    file_path = get_db_file(filename)

    if not file_path.exists():
        write_json(filename, default)
        return default

    try:
        content = file_path.read_text(encoding="utf-8").strip()

        if not content:
            return default

        return json.loads(
            content,
            parse_constant=_reject_constant
        )

    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError(
            f"Database file '{filename}' contains invalid JSON data."
        ) from exc


def write_json(filename: str, data: Any) -> None:
    """
    Write Python data as formatted JSON.

    Uses a temporary file and atomic replacement to reduce
    the risk of corrupting data during a write.
    """

    file_path = get_db_file(filename)
    temp_path = file_path.with_suffix(".tmp")

    try:
        serialized_data = json.dumps(
            data,
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        )

        with open(temp_path, "w", encoding="utf-8") as file:
            file.write(serialized_data)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, file_path)

    finally:
        if temp_path.exists():
            temp_path.unlink()
