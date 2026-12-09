import json
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from planner.storage import read_json, write_json
from project_board_base import ProjectBoardBase


BOARDS_FILE = "boards.json"
TASKS_FILE = "tasks.json"
TEAMS_FILE = "teams.json"
USERS_FILE = "users.json"

BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "out"

VALID_TASK_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETE"}


class ProjectBoardImplementation(ProjectBoardBase):
    """Concrete implementation of ProjectBoardBase using JSON storage."""

    # --------------------------------------------------
    # Helper methods
    # --------------------------------------------------

    def _parse_json(self, request: str) -> Dict[str, Any]:
        """Validate and parse a JSON request."""

        if not isinstance(request, str) or not request.strip():
            raise ValueError("Request must be a non-empty JSON string.")

        def reject_constant(value):
            raise ValueError(f"Invalid JSON constant: {value}")

        try:
            data = json.loads(request, parse_constant=reject_constant)
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError("Invalid JSON format.") from exc

        if not isinstance(data, dict):
            raise ValueError("Request JSON must be an object.")

        return data

    def _load_data(self, filename: str) -> List[Dict[str, Any]]:
        """Load and validate database records."""

        data = read_json(filename, [])

        if not isinstance(data, list):
            raise ValueError(f"Invalid database format in '{filename}'.")

        if not all(isinstance(record, dict) for record in data):
            raise ValueError(f"Invalid record in database '{filename}'.")

        return data

    def _save_data(
        self, filename: str, data: List[Dict[str, Any]]
    ) -> None:
        """Save database records."""

        write_json(filename, data)

    def _validate_string(
        self,
        value: Any,
        field_name: str,
        max_length: int = None
    ) -> str:
        """Validate a required string."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"'{field_name}' must be a non-empty string.")

        value = value.strip()

        if max_length is not None and len(value) > max_length:
            raise ValueError(
                f"'{field_name}' cannot exceed {max_length} characters."
            )

        return value

    def _current_time(self) -> str:
        """Return the current UTC timestamp."""

        return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    def _find_record(
        self,
        records: List[Dict[str, Any]],
        record_id: str,
        record_type: str
    ) -> Dict[str, Any]:
        """Find a database record by ID."""

        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError(f"Missing or invalid {record_type} ID.")

        for record in records:
            if record.get("id") == record_id:
                return record

        raise ValueError(
            f"{record_type.capitalize()} with id '{record_id}' not found."
        )

    def _get_team_members(self, team: Dict[str, Any]) -> List[str]:
        """Validate and return team membership."""

        members = team.get("users", [])

        if not isinstance(members, list):
            raise ValueError("Invalid team membership data.")

        if not all(
            isinstance(member_id, str) and member_id.strip()
            for member_id in members
        ):
            raise ValueError("Invalid team membership data.")

        return members

    # --------------------------------------------------
    # Board APIs
    # --------------------------------------------------

    def create_board(self, request: str) -> str:
        """Create a new project board."""

        payload = self._parse_json(request)

        name = self._validate_string(payload.get("name"), "name", 64)
        description = self._validate_string(
            payload.get("description"), "description", 128
        )
        team_id = self._validate_string(payload.get("team_id"), "team_id")
        creation_time = self._validate_string(
            payload.get("creation_time"), "creation_time"
        )

        teams = self._load_data(TEAMS_FILE)
        self._find_record(teams, team_id, "team")

        boards = self._load_data(BOARDS_FILE)

        for board in boards:
            if (
                board.get("team_id") == team_id
                and board.get("name") == name
            ):
                raise ValueError(
                    f"Board name '{name}' already exists for this team."
                )

        board_id = str(uuid.uuid4())

        new_board = {
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "creation_time": creation_time,
            "status": "OPEN",
            "end_time": None,
        }

        boards.append(new_board)
        self._save_data(BOARDS_FILE, boards)

        return json.dumps({"id": board_id})

    def close_board(self, request: str) -> str:
        """Close a board only when all its tasks are complete."""

        payload = self._parse_json(request)
        board_id = payload.get("id")

        boards = self._load_data(BOARDS_FILE)
        board = self._find_record(boards, board_id, "board")

        if board.get("status") != "OPEN":
            raise ValueError("Only OPEN boards can be closed.")

        tasks = self._load_data(TASKS_FILE)

        board_tasks = [
            task for task in tasks
            if task.get("board_id") == board_id
        ]

        incomplete_tasks = [
            task for task in board_tasks
            if task.get("status") != "COMPLETE"
        ]

        if incomplete_tasks:
            raise ValueError(
                "Cannot close the board. All tasks must be COMPLETE."
            )

        # An empty board can be closed because it has no incomplete tasks.
        board["status"] = "CLOSED"
        board["end_time"] = self._current_time()

        self._save_data(BOARDS_FILE, boards)

        return json.dumps({
            "status": "closed",
            "id": board_id,
            "end_time": board["end_time"]
        })

    def add_task(self, request: str) -> str:
        """Add a task to an OPEN board."""

        payload = self._parse_json(request)

        title = self._validate_string(payload.get("title"), "title", 64)
        description = self._validate_string(
            payload.get("description"), "description", 128
        )
        user_id = self._validate_string(payload.get("user_id"), "user_id")
        creation_time = self._validate_string(
            payload.get("creation_time"), "creation_time"
        )

        # board_id identifies the destination board.
        # id is also accepted for backward compatibility.
        board_id = payload.get("board_id", payload.get("id"))
        board_id = self._validate_string(board_id, "board_id")

        boards = self._load_data(BOARDS_FILE)
        board = self._find_record(boards, board_id, "board")

        if board.get("status") != "OPEN":
            raise ValueError("Tasks can only be added to an OPEN board.")

        # Verify that the assigned user exists.
        users = self._load_data(USERS_FILE)
        self._find_record(users, user_id, "user")

        # Verify that the assigned user belongs to the board's team.
        teams = self._load_data(TEAMS_FILE)
        team = self._find_record(
            teams, board.get("team_id"), "team"
        )

        members = self._get_team_members(team)

        if user_id not in members:
            raise ValueError(
                "The assigned user must be a member of the board's team."
            )

        tasks = self._load_data(TASKS_FILE)

        for task in tasks:
            if (
                task.get("board_id") == board_id
                and task.get("title") == title
            ):
                raise ValueError(
                    f"Task title '{title}' already exists on this board."
                )

        task_id = str(uuid.uuid4())

        new_task = {
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "creation_time": creation_time,
            "status": "OPEN",
        }

        tasks.append(new_task)
        self._save_data(TASKS_FILE, tasks)

        return json.dumps({"id": task_id})

    def update_task_status(self, request: str) -> str:
        """Update the status of a task."""

        payload = self._parse_json(request)

        task_id = payload.get("id")
        status = payload.get("status")

        if not isinstance(status, str):
            raise ValueError("Invalid task status.")

        status = status.strip().upper()

        if status not in VALID_TASK_STATUSES:
            raise ValueError(
                "Status must be OPEN, IN_PROGRESS, or COMPLETE."
            )

        tasks = self._load_data(TASKS_FILE)
        task = self._find_record(tasks, task_id, "task")

        boards = self._load_data(BOARDS_FILE)
        board = self._find_record(
            boards, task.get("board_id"), "board"
        )

        if board.get("status") != "OPEN":
            raise ValueError(
                "Tasks on a CLOSED board cannot be updated."
            )

        task["status"] = status
        self._save_data(TASKS_FILE, tasks)

        return json.dumps({
            "status": "updated",
            "id": task_id,
            "task_status": status
        })

    def list_boards(self, request: str) -> str:
        """List all OPEN boards belonging to a team."""

        payload = self._parse_json(request)
        team_id = payload.get("id")

        teams = self._load_data(TEAMS_FILE)
        self._find_record(teams, team_id, "team")

        boards = self._load_data(BOARDS_FILE)

        result = [
            {
                "id": board.get("id", ""),
                "name": board.get("name", "")
            }
            for board in boards
            if (
                board.get("team_id") == team_id
                and board.get("status") == "OPEN"
            )
        ]

        return json.dumps(result)

    def export_board(self, request: str) -> str:
        """Export a board and its tasks into a text file."""

        payload = self._parse_json(request)
        board_id = payload.get("id")

        boards = self._load_data(BOARDS_FILE)
        board = self._find_record(boards, board_id, "board")

        tasks = self._load_data(TASKS_FILE)
        users = self._load_data(USERS_FILE)

        board_tasks = [
            task for task in tasks
            if task.get("board_id") == board_id
        ]

        user_lookup = {
            user.get("id"): user
            for user in users
        }

        OUT_DIR.mkdir(parents=True, exist_ok=True)

        filename = f"board_{board_id}.txt"
        file_path = OUT_DIR / filename

        lines = [
            "=" * 60,
            f"PROJECT BOARD: {board.get('name', '')}",
            "=" * 60,
            "",
            f"Description : {board.get('description', '')}",
            f"Board ID    : {board_id}",
            f"Status      : {board.get('status', '')}",
            f"Created     : {board.get('creation_time', '')}",
            f"Closed      : {board.get('end_time') or 'Not closed'}",
            "",
            "-" * 60,
            f"TASKS ({len(board_tasks)})",
            "-" * 60,
            "",
        ]

        if not board_tasks:
            lines.append("No tasks have been added to this board.")
        else:
            for index, task in enumerate(board_tasks, start=1):
                user = user_lookup.get(task.get("user_id"), {})

                assignee = user.get(
                    "display_name",
                    user.get("name", "Unknown user")
                )

                lines.extend([
                    f"{index}. {task.get('title', '')}",
                    f"   Description : {task.get('description', '')}",
                    f"   Assignee    : {assignee}",
                    f"   Status      : {task.get('status', 'OPEN')}",
                    f"   Created     : {task.get('creation_time', '')}",
                    "",
                ])

        lines.append("=" * 60)

        file_path.write_text(
            "\n".join(lines),
            encoding="utf-8"
        )

        return json.dumps({"out_file": filename})
