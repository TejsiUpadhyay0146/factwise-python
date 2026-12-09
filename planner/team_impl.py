import json
import uuid

from datetime import datetime, timezone
from typing import Any, Dict, List

from planner.storage import read_json, write_json
from team_base import TeamBase


TEAMS_FILE = "teams.json"
USERS_FILE = "users.json"


class TeamImplementation(TeamBase):
    """Concrete implementation of TeamBase using JSON file storage."""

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

    def _load_teams(self) -> List[Dict[str, Any]]:
        """Load and validate team records."""

        teams = read_json(TEAMS_FILE, [])

        if not isinstance(teams, list):
            raise ValueError("Invalid teams database format.")

        if not all(isinstance(team, dict) for team in teams):
            raise ValueError("Invalid team record in database.")

        return teams

    def _save_teams(self, teams: List[Dict[str, Any]]) -> None:
        """Save team records."""

        write_json(TEAMS_FILE, teams)

    def _load_users(self) -> List[Dict[str, Any]]:
        """Load and validate user records."""

        users = read_json(USERS_FILE, [])

        if not isinstance(users, list):
            raise ValueError("Invalid users database format.")

        if not all(isinstance(user, dict) for user in users):
            raise ValueError("Invalid user record in database.")

        return users

    def _validate_string(
        self, value: Any, field_name: str, max_length: int
    ) -> str:
        """Validate a required string and its maximum length."""

        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"'{field_name}' must be a non-empty string.")

        value = value.strip()

        if len(value) > max_length:
            raise ValueError(
                f"'{field_name}' cannot exceed {max_length} characters."
            )

        return value

    def _find_user(
        self, users: List[Dict[str, Any]], user_id: str
    ) -> Dict[str, Any]:
        """Find a user by ID."""

        if not isinstance(user_id, str) or not user_id.strip():
            raise ValueError("Missing or invalid user ID.")

        for user in users:
            if user.get("id") == user_id:
                return user

        raise ValueError(f"User with id '{user_id}' not found.")

    def _find_team(
        self, teams: List[Dict[str, Any]], team_id: str
    ) -> Dict[str, Any]:
        """Find a team by ID."""

        if not isinstance(team_id, str) or not team_id.strip():
            raise ValueError("Missing or invalid team ID.")

        for team in teams:
            if team.get("id") == team_id:
                return team

        raise ValueError(f"Team with id '{team_id}' not found.")

    def _get_members(self, team: Dict[str, Any]) -> List[str]:
        """Get and validate a team's membership list."""

        members = team.get("users", [])

        if not isinstance(members, list):
            raise ValueError("Invalid team membership data.")

        if not all(
            isinstance(member_id, str) and member_id.strip()
            for member_id in members
        ):
            raise ValueError("Invalid team membership data.")

        return members

    def _validate_user_ids(
        self, user_ids: Any, users: List[Dict[str, Any]]
    ) -> List[str]:
        """Validate a list of user IDs and remove duplicates."""

        if not isinstance(user_ids, list):
            raise ValueError("'users' must be a list.")

        if len(user_ids) > 50:
            raise ValueError(
                "A maximum of 50 users can be processed at once."
            )

        validated_ids = []

        for user_id in user_ids:
            self._find_user(users, user_id)

            if user_id not in validated_ids:
                validated_ids.append(user_id)

        return validated_ids

    # --------------------------------------------------
    # Team APIs
    # --------------------------------------------------

    def create_team(self, request: str) -> str:
        """Create a new team."""

        payload = self._parse_json(request)

        name = self._validate_string(payload.get("name"), "name", 64)
        description = self._validate_string(
            payload.get("description"), "description", 128
        )
        admin_id = payload.get("admin")

        users = self._load_users()
        self._find_user(users, admin_id)

        teams = self._load_teams()

        for team in teams:
            if team.get("name") == name:
                raise ValueError(f"Team name '{name}' already exists.")

        team_id = str(uuid.uuid4())

        creation_time = datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        new_team = {
            "id": team_id,
            "name": name,
            "description": description,
            "admin": admin_id,
            "creation_time": creation_time,
            "users": [admin_id],
        }

        teams.append(new_team)
        self._save_teams(teams)

        return json.dumps({"id": team_id})

    def list_teams(self) -> str:
        """List all teams."""

        teams = self._load_teams()

        result = [
            {
                "name": team.get("name", ""),
                "description": team.get("description", ""),
                "creation_time": team.get("creation_time", ""),
                "admin": team.get("admin", ""),
            }
            for team in teams
        ]

        return json.dumps(result)

    def describe_team(self, request: str) -> str:
        """Describe a team using its ID."""

        payload = self._parse_json(request)
        team_id = payload.get("id")

        teams = self._load_teams()
        team = self._find_team(teams, team_id)

        result = {
            "name": team.get("name", ""),
            "description": team.get("description", ""),
            "creation_time": team.get("creation_time", ""),
            "admin": team.get("admin", ""),
        }

        return json.dumps(result)

    def update_team(self, request: str) -> str:
        """Update team details."""

        payload = self._parse_json(request)

        team_id = payload.get("id")
        updates = payload.get("team")

        if not isinstance(updates, dict):
            raise ValueError("Missing or invalid 'team' object.")

        allowed_fields = {"name", "description", "admin"}
        unknown_fields = set(updates.keys()) - allowed_fields

        if unknown_fields:
            raise ValueError(
                f"Unsupported team fields: {', '.join(sorted(unknown_fields))}"
            )

        if not updates:
            raise ValueError(
                "At least one field must be provided for updating."
            )

        teams = self._load_teams()
        team = self._find_team(teams, team_id)

        if "name" in updates:
            new_name = self._validate_string(
                updates["name"], "name", 64
            )

            for existing_team in teams:
                if (
                    existing_team.get("name") == new_name
                    and existing_team.get("id") != team_id
                ):
                    raise ValueError(
                        f"Team name '{new_name}' already exists."
                    )

            team["name"] = new_name

        if "description" in updates:
            team["description"] = self._validate_string(
                updates["description"], "description", 128
            )

        if "admin" in updates:
            new_admin = updates["admin"]

            users = self._load_users()
            self._find_user(users, new_admin)

            members = self._get_members(team)

            if new_admin not in members:
                members.append(new_admin)

            team["users"] = members
            team["admin"] = new_admin

        self._save_teams(teams)

        return json.dumps({
            "status": "updated",
            "id": team_id
        })

    def add_users_to_team(self, request: str) -> str:
        """Add users to a team."""

        payload = self._parse_json(request)

        team_id = payload.get("id")
        requested_users = payload.get("users")

        teams = self._load_teams()
        team = self._find_team(teams, team_id)

        users = self._load_users()
        user_ids = self._validate_user_ids(requested_users, users)

        members = self._get_members(team)

        added_count = 0

        for user_id in user_ids:
            if user_id not in members:
                members.append(user_id)
                added_count += 1

        team["users"] = members
        self._save_teams(teams)

        return json.dumps({
            "status": "updated",
            "id": team_id,
            "added_users": added_count
        })

    def remove_users_from_team(self, request: str) -> str:
        """Remove users from a team."""

        payload = self._parse_json(request)

        team_id = payload.get("id")
        requested_users = payload.get("users")

        teams = self._load_teams()
        team = self._find_team(teams, team_id)

        users = self._load_users()
        user_ids = self._validate_user_ids(requested_users, users)

        members = self._get_members(team)

        admin_id = team.get("admin")

        if admin_id in user_ids:
            raise ValueError(
                "The team admin cannot be removed. Assign another admin first."
            )

        for user_id in user_ids:
            if user_id not in members:
                raise ValueError(
                    f"User '{user_id}' is not a member of this team."
                )

        team["users"] = [
            member_id
            for member_id in members
            if member_id not in user_ids
        ]

        self._save_teams(teams)

        return json.dumps({
            "status": "updated",
            "id": team_id,
            "removed_users": len(user_ids)
        })

    def list_team_users(self, request: str) -> str:
        """List all users belonging to a team."""

        payload = self._parse_json(request)
        team_id = payload.get("id")

        teams = self._load_teams()
        team = self._find_team(teams, team_id)

        users = self._load_users()
        members = self._get_members(team)

        result = []

        users_by_id = {
            user.get("id"): user
            for user in users
        }

        for user_id in members:
            user = users_by_id.get(user_id)

            if user is not None:
                result.append({
                    "id": user.get("id", ""),
                    "name": user.get("name", ""),
                    "display_name": user.get("display_name", "")
                })

        return json.dumps(result)
