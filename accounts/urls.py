from django.urls import path

from accounts import views

urlpatterns = [
    path("register/", views.register, name="register"),
    path("login/", views.StyledLoginView.as_view(), name="login"),
    path("logout/", views.StyledLogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("password/", views.StyledPasswordChangeView.as_view(), name="password_change"),
    path("password/done/", views.StyledPasswordChangeDoneView.as_view(), name="password_done"),
    path("password-reset/", views.StyledPasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", views.StyledPasswordResetDoneView.as_view(), name="password_reset_done"),
    path(
        "reset/<uidb64>/<token>/",
        views.StyledPasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path("reset/done/", views.StyledPasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("delete/", views.delete_account, name="delete_account"),
]
