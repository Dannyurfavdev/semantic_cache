from django.urls import path
from .views import PromptView, DashboardView

urlpatterns = [
    path("prompt/", PromptView.as_view()),

    path("dashboard/", DashboardView.as_view()),
]