import json
import uuid

from datetime import datetime, timezone
from typing import Any, Dict, List

from planner.storage import read_json, write_json
from user_base import UserBase


USERS_FILE = "users.json"
TEAMS_FILE = "teams.json"


class UserImplementation(UserBase):
    """Concrete implementation of UserBase using JSON file storage."""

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
            data = json.loads(
                request,
                parse_constant=reject_constant
            )
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError("Invalid JSON format.") from exc

        if not isinstance(data, dict):
            raise ValueError("Request JSON must be an object.")

        return data

    def _load_users(self) -> List[Dict[str, Any]]:
        """Load all users from local storage."""

        data = read_json(USERS_FILE, [])

        if not isinstance(data, list):
            raise ValueError("Invalid users database format.")

        return data

    def _save_users(self, users: List[Dict[str, Any]]) -> None:
        """Save users to local storage."""

        write_json(USERS_FILE, users)

    def _find_user_by_id(
        self,
        users: List[Dict[str, Any]],
        user_id: str
    ) -> Dict[str, Any]:
        """Find a user using their unique ID."""

        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("Missing or invalid user ID.")

        for user in users:
            if user.get("id") == user_id:
                return user

        raise ValueError(f"User with id '{user_id}' not found.")

    def _validate_string(
        self,
        value: Any,
        field_name: str,
        max_length: int
    ) -> str:
        """Validate a non-empty string and its maximum length."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"'{field_name}' must be a non-empty string."
            )

        if len(value) > max_length:
            raise ValueError(
                f"'{field_name}' cannot exceed {max_length} characters."
            )

        return value.strip()

    # --------------------------------------------------
    # 1. Create User
    # --------------------------------------------------

    def create_user(self, request: str) -> str:
        """
        Create a new user.

        Username must be unique.
        """

        payload = self._parse_json(request)

        name = self._validate_string(
            payload.get("name"),
            "name",
            64
        )

        display_name = self._validate_string(
            payload.get("display_name"),
            "display_name",
            64
        )

        users = self._load_users()

        # Check username uniqueness
        for user in users:
            if user.get("name") == name:
                raise ValueError(
                    f"User name '{name}' already exists."
                )

        user_id = str(uuid.uuid4())

        creation_time = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S")

        new_user = {
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "creation_time": creation_time
        }

        users.append(new_user)

        self._save_users(users)

        return json.dumps({"id": user_id})

    # --------------------------------------------------
    # 2. List All Users
    # --------------------------------------------------

    def list_users(self) -> str:
        """
        Return all users.

        Output follows the UserBase schema.
        """

        users = self._load_users()

        result = []

        for user in users:
            result.append({
                "name": user.get("name", ""),
                "display_name": user.get("display_name", ""),
                "creation_time": user.get("creation_time", "")
            })

        return json.dumps(result)

    # --------------------------------------------------
    # 3. Describe User
    # --------------------------------------------------

    def describe_user(self, request: str) -> str:
        """
        Return details of a particular user.
        """

        payload = self._parse_json(request)

        user_id = payload.get("id")

        users = self._load_users()

        user = self._find_user_by_id(users, user_id)

        response = {
            "name": user.get("name", ""),
            "description": user.get("display_name", ""),
            "creation_time": user.get("creation_time", "")
        }

        return json.dumps(response)

    # --------------------------------------------------
    # 4. Update User
    # --------------------------------------------------

    def update_user(self, request: str) -> str:
        """
        Update user details.

        Username cannot be changed.
        Display name can be updated.
        """

        payload = self._parse_json(request)

        user_id = payload.get("id")

        user_updates = payload.get("user")

        if not isinstance(user_updates, dict):
            raise ValueError(
                "Missing or invalid 'user' object."
            )

        if "name" in user_updates:
            raise ValueError(
                "Username cannot be updated."
            )

        allowed_fields = {"display_name"}

        unknown_fields = set(user_updates.keys()) - allowed_fields

        if unknown_fields:
            raise ValueError(
                f"Unsupported user fields: {', '.join(unknown_fields)}"
            )

        if not user_updates:
            raise ValueError(
                "At least one field must be provided for updating."
            )

        users = self._load_users()

        user = self._find_user_by_id(users, user_id)

        if "display_name" in user_updates:
            display_name = self._validate_string(
                user_updates["display_name"],
                "display_name",
                128
            )

            user["display_name"] = display_name

        self._save_users(users)

        return json.dumps({
            "status": "updated",
            "id": user_id
        })

    # --------------------------------------------------
    # 5. Get User Teams
    # --------------------------------------------------

    def get_user_teams(self, request: str) -> str:
        """
        Return all teams in which the user is a member
        or administrator.
        """

        payload = self._parse_json(request)

        user_id = payload.get("id")

        users = self._load_users()

        # Ensure the requested user exists
        self._find_user_by_id(users, user_id)

        teams = read_json(TEAMS_FILE, [])

        if not isinstance(teams, list):
            raise ValueError("Invalid teams database format.")

        result = []

        for team in teams:

            if not isinstance(team, dict):
                raise ValueError("Invalid team record in database.")

            members = team.get("users", [])

            if not isinstance(members, list):
                members = []

            is_admin = team.get("admin") == user_id
            is_member = user_id in members

            if is_admin or is_member:

                result.append({
                    "name": team.get("name", ""),
                    "description": team.get("description", ""),
                    "creation_time": team.get("creation_time", "")
                })

        return json.dumps(result)
