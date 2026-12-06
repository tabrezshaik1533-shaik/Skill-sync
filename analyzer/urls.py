from django.urls import path

from analyzer import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("analyze/", views.analyze, name="analyze"),
    path("analyses/<int:pk>/", views.result, name="result"),
    path("analyses/<int:pk>/delete/", views.delete_analysis, name="delete_analysis"),
]
