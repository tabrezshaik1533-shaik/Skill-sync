from django.contrib import admin

from analyzer.models import Analysis


@admin.register(Analysis)
class AnalysisAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "job_title",
        "overall_score",
        "skill_score",
        "semantic_score",
        "ai_available",
        "created_at",
    )
    list_filter = ("ai_available", "created_at")
    search_fields = ("user__username", "user__email", "job_title", "original_filename")
    readonly_fields = ("created_at",)
