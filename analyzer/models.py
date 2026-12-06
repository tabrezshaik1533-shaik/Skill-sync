from django.db import models
from django.conf import settings


class Analysis(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="analyses",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    job_title = models.CharField(max_length=120, blank=True)
    original_filename = models.CharField(max_length=255)
    job_description = models.TextField()
    resume_text = models.TextField()
    skill_score = models.PositiveSmallIntegerField(null=True, blank=True)
    semantic_score = models.PositiveSmallIntegerField()
    overall_score = models.PositiveSmallIntegerField()
    resume_skills = models.JSONField(default=list)
    required_skills = models.JSONField(default=list)
    matched_skills = models.JSONField(default=list)
    missing_skills = models.JSONField(default=list)
    suggestions = models.TextField()
    ai_available = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self):
        title = self.job_title or "Untitled role"
        return f"{title} ({self.overall_score}%)"

    @property
    def extra_skills(self):
        matched = set(self.matched_skills or [])
        return [skill for skill in (self.resume_skills or []) if skill not in matched]
