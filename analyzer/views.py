import logging
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET

from analyzer.forms import AnalysisForm
from analyzer.models import Analysis
from analyzer.services.engine import build_report
from analyzer.services.parsing import extract_resume_text

logger = logging.getLogger("analyzer")


def health(request):
    return HttpResponse("ok", content_type="text/plain")


def page_not_found(request, exception):
    return render(request, "404.html", status=404)


def server_error(request):
    return render(request, "500.html", status=500)


@require_GET
def home(request):
    return render(request, "home.html")


def _analyses_today(user):
    return Analysis.objects.filter(user=user, created_at__date=timezone.localdate()).count()


@login_required
def dashboard(request):
    queryset = Analysis.objects.filter(user=request.user)
    average = queryset.aggregate(value=Avg("overall_score"))["value"]
    page = Paginator(queryset, 10).get_page(request.GET.get("page"))
    return render(
        request,
        "analyzer/dashboard.html",
        {
            "page_obj": page,
            "analysis_count": queryset.count(),
            "average_score": round(average) if average is not None else None,
            "used_today": _analyses_today(request.user),
            "daily_limit": settings.ANALYSIS_DAILY_LIMIT,
        },
    )


@login_required
def analyze(request):
    used_today = _analyses_today(request.user)
    limit = settings.ANALYSIS_DAILY_LIMIT
    form = AnalysisForm()

    if request.method == "POST":
        if used_today >= limit:
            messages.error(
                request,
                f"You have reached today's limit of {limit} analyses. Try again tomorrow.",
            )
            return redirect("dashboard")

        form = AnalysisForm(request.POST, request.FILES)
        if form.is_valid():
            upload = form.cleaned_data["resume"]
            raw = upload.read()
            try:
                resume_text = extract_resume_text(raw, upload.name)
            except ValueError as exc:
                form.add_error("resume", str(exc))
            except Exception:
                logger.warning("Resume parse failed for user %s", request.user.pk)
                form.add_error(
                    "resume",
                    "Unable to analyze this resume. Please check that your file is valid.",
                )
            else:
                resume_text = resume_text.strip()
                if not resume_text:
                    form.add_error(
                        "resume",
                        "No readable text found in your resume. Scanned images need a text-based PDF or DOCX.",
                    )
                else:
                    resume_text = resume_text[: settings.RESUME_TEXT_LIMIT]
                    report = build_report(resume_text, form.cleaned_data["job_description"])
                    analysis = Analysis.objects.create(
                        user=request.user,
                        job_title=form.cleaned_data["job_title"],
                        original_filename=Path(upload.name).name[:255],
                        job_description=form.cleaned_data["job_description"],
                        resume_text=resume_text,
                        skill_score=report["skill_score"],
                        semantic_score=report["semantic_score"],
                        overall_score=report["overall_score"],
                        resume_skills=report["resume_skills"],
                        required_skills=report["required_skills"],
                        matched_skills=report["matched_skills"],
                        missing_skills=report["missing_skills"],
                        suggestions=report["suggestions"],
                        ai_available=report["ai_available"],
                    )
                    return redirect("result", pk=analysis.pk)

    return render(
        request,
        "analyzer/analyze.html",
        {
            "form": form,
            "used_today": used_today,
            "daily_limit": limit,
        },
    )


@login_required
def result(request, pk):
    analysis = get_object_or_404(Analysis, pk=pk, user=request.user)
    return render(request, "analyzer/result.html", {"analysis": analysis})


@login_required
def delete_analysis(request, pk):
    analysis = get_object_or_404(Analysis, pk=pk, user=request.user)
    if request.method == "POST":
        analysis.delete()
        messages.success(request, "Analysis deleted.")
        return redirect("dashboard")
    return render(request, "analyzer/confirm_delete.html", {"analysis": analysis})
