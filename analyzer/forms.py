from pathlib import Path

from django import forms

from analyzer.services.parsing import SUPPORTED_EXTENSIONS, extension_of

MAX_RESUME_BYTES = 5 * 1024 * 1024


class AnalysisForm(forms.Form):
    job_title = forms.CharField(
        max_length=120,
        required=False,
        label="Job title",
        widget=forms.TextInput(attrs={"placeholder": "Backend engineer"}),
    )
    job_description = forms.CharField(
        label="Job description",
        min_length=40,
        max_length=20000,
        widget=forms.Textarea(
            attrs={
                "rows": 8,
                "placeholder": "Paste the full job description, including required skills.",
            }
        ),
        error_messages={
            "required": "Please enter a job description.",
            "min_length": "Enter at least 40 characters so the comparison has enough text.",
        },
    )
    resume = forms.FileField(
        label="Resume",
        error_messages={"required": "Please upload your resume."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "input"

    def clean_job_title(self):
        return " ".join(self.cleaned_data.get("job_title", "").split())

    def clean_job_description(self):
        return self.cleaned_data["job_description"].strip()

    def clean_resume(self):
        upload = self.cleaned_data["resume"]
        if upload.size > MAX_RESUME_BYTES:
            raise forms.ValidationError("Resume must be 5 MB or smaller.")

        extension = extension_of(upload.name)
        if extension not in SUPPORTED_EXTENSIONS:
            raise forms.ValidationError("Only PDF and DOCX files are supported.")

        header = upload.read(8)
        upload.seek(0)
        if extension == "pdf" and not header.startswith(b"%PDF"):
            raise forms.ValidationError("That file is not a valid PDF.")
        if extension == "docx" and not header.startswith(b"PK"):
            raise forms.ValidationError("That file is not a valid DOCX.")

        upload.name = Path(upload.name).name
        return upload
