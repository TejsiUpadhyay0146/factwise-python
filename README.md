# FactWise – Team Project Planner

## 1. Project Overview

The **Team Project Planner** is a Django-based application that provides APIs for managing users, teams, project boards, and tasks.

The application allows users to create and manage teams, assign users to teams, create project boards, manage tasks, track task progress, and export project board details.

The project uses local JSON file storage for application data persistence, keeping the implementation lightweight and independent of an external database server.

## 2. Key Features

### User Management
- Create users with unique usernames.
- List all registered users.
- Retrieve individual user details.
- Update user display names.
- Retrieve teams associated with a user.

### Team Management
- Create teams with a designated administrator.
- List and describe teams.
- Update team information.
- Add and remove team members.
- Retrieve the members of a team.
- Automatically include the team administrator as a member.

### Project Board Management
- Create project boards associated with teams.
- List open project boards.
- Close boards when all their tasks are completed.
- Export project board details into text files.

### Task Management
- Create tasks within project boards.
- Assign tasks to existing team members.
- Update task statuses.
- Support three task statuses:
  - OPEN
  - IN_PROGRESS
  - COMPLETE
- Prevent task creation on closed boards.

## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Django 3.0.5 | Backend framework and API routing |
| JSON | Local application data storage |
| SQLite | Django framework database configuration |

## 4. Project Structure

```text
factwise-python/
│
├── planner/
│   ├── __init__.py
│   ├── views.py
│   ├── urls.py
│   ├── storage.py
│   ├── user_impl.py
│   ├── team_impl.py
│   └── board_impl.py
│
├── planner_project/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── db/
│   └── JSON persistence files
│
├── out/
│   └── Exported project board files
│
├── user_base.py
├── team_base.py
├── project_board_base.py
├── manage.py
├── requirements.txt
├── ProblemStatement.md
└── README.md
```

## 5. Installation and Setup

### Prerequisites
- Python installed on your system.
- pip package manager.

### Step 1: Clone the repository

```bash
git clone <repository-url>
cd factwise-python
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**
```powershell
venv\Scripts\activate
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run Django system checks

```bash
python manage.py check
```

### Step 5: Start the development server

```bash
python manage.py runserver
```

The application will be available at:

```text
http://127.0.0.1:8000/
```

API endpoints are available under:

```text
http://127.0.0.1:8000/api/
```

The root URL does not provide a homepage; the application is designed around API endpoints.

## 6. API Documentation

All APIs accept and return JSON data, except the board export API, which creates a text file and returns its filename.

### User APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/users/create/` | Create a user |
| GET | `/api/users/list/` | List users |
| POST | `/api/users/describe/` | Get user details |
| PUT | `/api/users/update/` | Update user details |
| POST | `/api/users/teams/` | Get user's teams |

Example – Create User:

```json
{
  "name": "factwise",
  "display_name": "factwise"
}
```

### Team APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/teams/create/` | Create a team |
| GET | `/api/teams/list/` | List teams |
| POST | `/api/teams/describe/` | Get team details |
| PUT | `/api/teams/update/` | Update team details |
| POST | `/api/teams/add_users/` | Add team members |
| POST | `/api/teams/remove_users/` | Remove team members |
| POST | `/api/teams/users/` | List team members |

Example – Create Team:

```json
{
  "name": "Development Team",
  "description": "Team for development projects",
  "admin": "<user_id>"
}
```

### Project Board APIs

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/boards/create/` | Create a project board |
| POST | `/api/boards/list/` | List open boards for a team |
| POST | `/api/boards/close/` | Close a project board |
| POST | `/api/boards/add_task/` | Add a task |
| PUT | `/api/boards/update_task_status/` | Update task status |
| POST | `/api/boards/export/` | Export board details |

Example – Create Board:

```json
{
  "name": "Project Alpha",
  "description": "Initial development project",
  "team_id": "<team_id>",
  "creation_time": "2026-12-09 14:30:00"
}
```

Example – Add Task:

```json
{
  "board_id": "<board_id>",
  "title": "Complete project setup",
  "description": "Set up the initial project structure",
  "user_id": "<user_id>",
  "creation_time": "2026-12-09 14:35:00"
}
```

Example – Update Task Status:

```json
{
  "id": "<task_id>",
  "status": "IN_PROGRESS"
}
```

## 7. Data Storage and Persistence

The application uses local JSON files to persist users, teams, project boards, and tasks.

The storage module (`planner/storage.py`) provides reusable functions for reading and writing JSON data.

Key implementation details:

- All application JSON persistence files are stored inside the `db/` directory.
- Database directories are created automatically when required.
- JSON files are validated when read.
- Writes use temporary files and atomic replacement to reduce the risk of incomplete writes.
- UUIDs are used to identify users, teams, boards, and tasks.

Generated board export files are stored in the `out/` directory.

## 8. Validation and Error Handling

The application includes validation to handle invalid inputs and maintain data consistency.

Examples include:

- Required field validation.
- Maximum length validation for names and descriptions.
- Unique username and team name validation.
- Verification that referenced users and teams exist.
- Validation of task statuses.
- Restricting task assignment to members of the board's team.
- Preventing removal of a team's administrator.
- Restricting board closure until all tasks are completed.
- Limiting a single team-member addition or removal request to 50 users.
- Handling malformed JSON and invalid request data.

The Django API layer returns appropriate HTTP status codes, including:
- `200` – Successful request.
- `400` – Invalid request or data.
- `404` – Unknown API action.
- `405` – Unsupported HTTP method.
- `500` – Unexpected server error.

## 9. Design Decisions and Thought Process

The project follows an object-oriented and modular design.

**Abstraction:** The provided base classes define the expected API contracts. Concrete implementation classes extend these abstractions.

**Separation of concerns:** User, team, project board, and storage logic are maintained in separate modules.

**Reusable storage:** Common JSON read and write operations are centralized in a storage module to avoid duplicated file-handling logic.

**Data integrity:** UUID identifiers, input validation, relationship checks, and business rules help maintain consistency across application data.

**Lightweight persistence:** JSON file storage was selected to satisfy the local persistence requirement without introducing an external database dependency.

**API-based interaction:** Django views expose the functionality through HTTP endpoints, keeping application logic separate from request handling.

## 10. Assumptions and Implementation Notes

- Usernames are unique and cannot be changed after creation.
- A user's display name is used as the description returned by the user-description API because the provided user model does not define a separate description field.
- A team's administrator is automatically included in its membership.
- The administrator cannot be removed from their own team.
- A task must be assigned to an existing member of the board's team.
- A board can be closed only after all its tasks are marked `COMPLETE`.
- Empty boards can be closed.
- Only open boards are returned by the board-list API.
- Exported board reports are generated as text files in the `out/` directory.

## 11. Future Improvements

- Add automated unit and integration tests.
- Introduce authentication and role-based authorization.
- Add pagination for large collections.
- Improve concurrent-write protection for local file storage.
- Add API documentation using Swagger or OpenAPI.
- Introduce a web-based frontend for easier interaction.

---

**Developed as part of the FactWise coding challenge.**