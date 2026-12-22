from django.urls import path

from . import views

app_name = "activities"

# APPEND_SLASH is False in settings, so URLs must be requested exactly as written here.
urlpatterns = [
    path("write/prompt/", views.write_prompt, name="write_prompt"),
    path("write/submit/", views.write_submit, name="write_submit"),
]
