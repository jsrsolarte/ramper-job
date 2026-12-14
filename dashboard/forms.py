from django import forms

from .models import VacancyAnalysisReport


class VacancyAnalysisReportForm(forms.ModelForm):
    class Meta:
        model = VacancyAnalysisReport
        fields = ("reason", "explanation")
        widgets = {
            "reason": forms.Select(attrs={"required": True}),
            "explanation": forms.Textarea(attrs={"rows": 4, "maxlength": 1200}),
        }

    def clean_explanation(self):
        return self.cleaned_data["explanation"].strip()


class VacancyAnalysisReportReviewForm(forms.ModelForm):
    class Meta:
        model = VacancyAnalysisReport
        fields = ("status", "internal_note")
        widgets = {"internal_note": forms.Textarea(attrs={"rows": 3, "maxlength": 1200})}

    def clean_internal_note(self):
        return self.cleaned_data["internal_note"].strip()
