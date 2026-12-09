import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from planner.user_impl import UserImplementation
from planner.team_impl import TeamImplementation
from planner.board_impl import ProjectBoardImplementation


# API implementation instances
user_api = UserImplementation()
team_api = TeamImplementation()
board_api = ProjectBoardImplementation()


def reject_constant(value):
    """Reject non-standard JSON constants such as NaN and Infinity."""
    raise ValueError(f"Invalid JSON constant: {value}")


def parse_request_body(request):
    """Parse and validate the incoming JSON request body."""

    try:
        data = json.loads(
            request.body.decode("utf-8"),
            parse_constant=reject_constant
        )

    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        raise ValueError(
            "Request body must contain valid JSON."
        ) from exc

    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object.")

    return data


def execute_api(method, request):
    """Execute an API method and return its JSON response."""

    try:
        payload = parse_request_body(request)

        result = method(json.dumps(payload, allow_nan=False))

        return JsonResponse(json.loads(result), safe=False)

    except ValueError as exc:
        return JsonResponse(
            {"error": str(exc)},
            status=400
        )

    except Exception:
        return JsonResponse(
            {"error": "An unexpected server error occurred."},
            status=500
        )


def handle_api_request(request, action, endpoints, unknown_action_message):
    """Validate the HTTP method and execute the requested API."""

    if action not in endpoints:
        return JsonResponse(
            {"error": unknown_action_message},
            status=404
        )

    method, allowed_http_method = endpoints[action]

    if request.method != allowed_http_method:
        return JsonResponse(
            {
                "error": (
                    f"This action requires "
                    f"{allowed_http_method}."
                )
            },
            status=405
        )

    if allowed_http_method == "GET":
        try:
            result = method()
            return JsonResponse(json.loads(result), safe=False)

        except ValueError as exc:
            return JsonResponse(
                {"error": str(exc)},
                status=400
            )

        except Exception:
            return JsonResponse(
                {"error": "An unexpected server error occurred."},
                status=500
            )

    return execute_api(method, request)


# --------------------------------------------------
# USER APIs
# --------------------------------------------------

@csrf_exempt
def user_api_view(request, action):

    endpoints = {
        "create": (user_api.create_user, "POST"),
        "list": (user_api.list_users, "GET"),
        "describe": (user_api.describe_user, "POST"),
        "update": (user_api.update_user, "PUT"),
        "teams": (user_api.get_user_teams, "POST"),
    }

    return handle_api_request(
        request,
        action,
        endpoints,
        "Unknown user action."
    )


# --------------------------------------------------
# TEAM APIs
# --------------------------------------------------

@csrf_exempt
def team_api_view(request, action):

    endpoints = {
        "create": (team_api.create_team, "POST"),
        "list": (team_api.list_teams, "GET"),
        "describe": (team_api.describe_team, "POST"),
        "update": (team_api.update_team, "PUT"),
        "add_users": (team_api.add_users_to_team, "POST"),
        "remove_users": (team_api.remove_users_from_team, "POST"),
        "users": (team_api.list_team_users, "POST"),
    }

    return handle_api_request(
        request,
        action,
        endpoints,
        "Unknown team action."
    )


# --------------------------------------------------
# PROJECT BOARD APIs
# --------------------------------------------------

@csrf_exempt
def board_api_view(request, action):

    endpoints = {
        "create": (board_api.create_board, "POST"),
        "close": (board_api.close_board, "POST"),
        "add_task": (board_api.add_task, "POST"),
        "update_task_status": (board_api.update_task_status, "PUT"),
        "list": (board_api.list_boards, "POST"),
        "export": (board_api.export_board, "POST"),
    }

    return handle_api_request(
        request,
        action,
        endpoints,
        "Unknown board action."
    )
