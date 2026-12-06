import os


def site_flags(request):
    return {
        "password_reset_enabled": bool(os.getenv("EMAIL_HOST", "").strip()),
    }
