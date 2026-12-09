from django.urls import path

from planner import views


urlpatterns = [
    # User APIs
    path("users/<str:action>/", views.user_api_view, name="user-api"),

    # Team APIs
    path("teams/<str:action>/", views.team_api_view, name="team-api"),

    # Project board APIs
    path("boards/<str:action>/", views.board_api_view, name="board-api"),
]
