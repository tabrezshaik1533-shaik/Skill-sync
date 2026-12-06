from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "SkillSync-test-9"


class AccountTests(TestCase):
    def test_register_logs_in_and_rejects_duplicate_email(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "ada",
                "email": "Ada@Example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertRedirects(response, reverse("dashboard"))
        user = User.objects.get(username="ada")
        self.assertEqual(user.email, "ada@example.com")
        self.client.logout()
        duplicate = self.client.post(
            reverse("register"),
            {
                "username": "ada2",
                "email": "ada@example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertContains(duplicate, "already exists")
        self.assertFalse(User.objects.filter(username="ada2").exists())

    def test_login_failure_and_profile_update(self):
        User.objects.create_user("ada", "ada@example.com", PASSWORD)
        failed = self.client.post(
            reverse("login"),
            {"username": "ada", "password": "wrong-password"},
        )
        self.assertContains(failed, "Please enter a correct username and password")
        self.client.login(username="ada", password=PASSWORD)
        updated = self.client.post(
            reverse("profile"),
            {"first_name": "Ada", "last_name": "Lovelace", "email": "ada@example.com"},
        )
        self.assertRedirects(updated, reverse("profile"))
        self.assertEqual(User.objects.get(username="ada").first_name, "Ada")

    def test_delete_account_requires_password(self):
        user = User.objects.create_user("ada", "ada@example.com", PASSWORD)
        self.client.login(username="ada", password=PASSWORD)
        wrong = self.client.post(reverse("delete_account"), {"password": "nope"})
        self.assertContains(wrong, "Password is incorrect")
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        deleted = self.client.post(reverse("delete_account"), {"password": PASSWORD})
        self.assertRedirects(deleted, reverse("home"))
        self.assertFalse(User.objects.filter(pk=user.pk).exists())

    def test_health_and_missing_page(self):
        self.assertContains(self.client.get(reverse("health")), "ok")
        self.assertEqual(self.client.get("/missing-page/").status_code, 404)
