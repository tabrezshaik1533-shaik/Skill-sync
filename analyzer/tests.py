import os
from io import BytesIO

import pymupdf
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from docx import Document

from analyzer.forms import MAX_RESUME_BYTES, AnalysisForm
from analyzer.services.engine import build_report
from analyzer.services.parsing import extract_resume_text
from analyzer.services.skills import extract_skills

User = get_user_model()
PASSWORD = "SkillSync-test-9"


def docx_bytes(paragraph, table_text=None):
    buffer = BytesIO()
    document = Document()
    document.add_paragraph(paragraph)
    if table_text:
        table = document.add_table(rows=1, cols=1)
        table.cell(0, 0).text = table_text
    document.save(buffer)
    return buffer.getvalue()


def pdf_bytes(text):
    document = pymupdf.open()
    page = document.new_page()
    if text:
        page.insert_text((72, 72), text)
    payload = document.tobytes()
    document.close()
    return payload


class SkillExtractionTests(TestCase):
    def test_java_does_not_match_javascript(self):
        found = extract_skills("Built interfaces with JavaScript, HTML, and CSS.")
        self.assertIn("JavaScript", found)
        self.assertIn("HTML", found)
        self.assertNotIn("Java", found)
        self.assertNotIn("Machine Learning", found)

    def test_sql_aliases_and_cpp(self):
        found = extract_skills("Services in C++ and PostgreSQL.")
        self.assertEqual(found, ["C++", "SQL"])

    def test_skill_gap_and_similarity(self):
        os.environ["SKILLSYNC_DISABLE_AI"] = "1"
        report = build_report(
            "Python developer who ships Django APIs and writes SQL.",
            "We need Python, Django, SQL, and Kubernetes experience for backend services.",
        )
        self.assertEqual(report["skill_score"], 75)
        self.assertEqual(report["matched_skills"], ["Python", "Django", "SQL"])
        self.assertEqual(report["missing_skills"], ["Kubernetes"])
        self.assertFalse(report["ai_available"])
        self.assertIn("Kubernetes", report["suggestions"])
        self.assertGreater(report["semantic_score"], 0)
        self.assertEqual(
            report["overall_score"],
            round(report["skill_score"] * 0.7 + report["semantic_score"] * 0.3),
        )

    def test_similarity_without_catalog_skills(self):
        os.environ["SKILLSYNC_DISABLE_AI"] = "1"
        report = build_report(
            "I bake sourdough bread every Sunday and sell loaves at the neighborhood market.",
            "Coordinate garden volunteers and write the weekly family newsletter for the park.",
        )
        self.assertIsNone(report["skill_score"])
        self.assertEqual(report["overall_score"], report["semantic_score"])
        self.assertLess(report["semantic_score"], 50)


class ParsingTests(TestCase):
    def test_docx_includes_table_text(self):
        text = extract_resume_text(
            docx_bytes("Backend work.", "Used Django and Redis."),
            "resume.docx",
        )
        self.assertIn("Backend work.", text)
        self.assertIn("Django", text)
        self.assertIn("Redis", text)

    def test_pdf_text_and_invalid_files(self):
        text = extract_resume_text(pdf_bytes("Python Django SQL"), "resume.pdf")
        self.assertIn("Python", text)
        with self.assertRaises(ValueError):
            extract_resume_text(b"not a pdf", "resume.pdf")
        with self.assertRaises(ValueError):
            extract_resume_text(b"PK not a docx", "resume.docx")


class AnalysisFlowTests(TestCase):
    def setUp(self):
        os.environ["SKILLSYNC_DISABLE_AI"] = "1"
        self.user = User.objects.create_user(
            username="ada",
            email="ada@example.com",
            password=PASSWORD,
        )
        self.client.login(username="ada", password=PASSWORD)
        self.job = (
            "Looking for a Python Django SQL engineer who has built REST APIs and uses Git."
        )

    def _upload(self, name, payload):
        return SimpleUploadedFile(name, payload)

    def test_login_required(self):
        self.client.logout()
        response = self.client.get(reverse("analyze"))
        self.assertRedirects(response, "/accounts/login/?next=/analyze/")

    def test_docx_analysis_is_saved(self):
        response = self.client.post(
            reverse("analyze"),
            {
                "job_title": "Backend engineer",
                "job_description": self.job,
                "resume": self._upload(
                    "ada.docx",
                    docx_bytes("Ada builds Python, Django, SQL, and REST API services with Git."),
                ),
            },
        )
        analysis = self.user.analyses.get()
        self.assertRedirects(response, reverse("result", args=[analysis.pk]))
        self.assertEqual(analysis.skill_score, 100)
        self.assertIn("Python", analysis.matched_skills)
        self.assertFalse(analysis.ai_available)
        follow = self.client.get(reverse("result", args=[analysis.pk]))
        self.assertContains(follow, "Backend engineer")
        self.assertContains(follow, "No missing skills")

    def test_pdf_analysis(self):
        response = self.client.post(
            reverse("analyze"),
            {
                "job_description": self.job,
                "resume": self._upload("ada.pdf", pdf_bytes("Python Django SQL REST API Git")),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.user.analyses.get().skill_score, 100)

    def test_invalid_pdf_and_short_description_show_errors(self):
        response = self.client.post(
            reverse("analyze"),
            {
                "job_description": "too short",
                "resume": self._upload("notes.pdf", b"hello"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "not a valid PDF")
        self.assertContains(response, "at least 40 characters")
        self.assertEqual(self.user.analyses.count(), 0)

    def test_empty_resume_text(self):
        response = self.client.post(
            reverse("analyze"),
            {
                "job_description": self.job,
                "resume": self._upload("blank.pdf", pdf_bytes("")),
            },
        )
        self.assertContains(response, "No readable text found")

    def test_other_user_cannot_view_or_delete(self):
        analysis = self.user.analyses.create(
            original_filename="ada.docx",
            job_description=self.job,
            resume_text="Python",
            semantic_score=10,
            overall_score=10,
            suggestions="note",
        )
        other = User.objects.create_user("grace", "grace@example.com", PASSWORD)
        self.client.logout()
        self.client.login(username="grace", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("result", args=[analysis.pk])).status_code, 404)
        self.assertEqual(
            self.client.post(reverse("delete_analysis", args=[analysis.pk])).status_code,
            404,
        )
        self.assertTrue(self.user.analyses.filter(pk=analysis.pk).exists())
        other.delete()

    def test_owner_can_delete(self):
        analysis = self.user.analyses.create(
            original_filename="ada.docx",
            job_description=self.job,
            resume_text="Python",
            semantic_score=10,
            overall_score=10,
            suggestions="note",
        )
        response = self.client.post(reverse("delete_analysis", args=[analysis.pk]))
        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(self.user.analyses.exists())

    @override_settings(ANALYSIS_DAILY_LIMIT=1)
    def test_daily_limit(self):
        payload = {
            "job_description": self.job,
            "resume": self._upload("ada.docx", docx_bytes("Python Django SQL REST API Git")),
        }
        self.assertEqual(self.client.post(reverse("analyze"), payload).status_code, 302)
        payload["resume"] = self._upload("ada.docx", docx_bytes("Python Django SQL REST API Git"))
        limited = self.client.post(reverse("analyze"), payload, follow=True)
        self.assertContains(limited, "today&#x27;s limit")
        self.assertEqual(self.user.analyses.count(), 1)

    def test_oversized_resume_is_rejected(self):
        upload = SimpleUploadedFile("resume.pdf", b"%PDF-1.4")
        upload.size = MAX_RESUME_BYTES + 1
        form = AnalysisForm(
            data={"job_description": self.job, "job_title": ""},
            files={"resume": upload},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("5 MB", form.errors["resume"][0])
