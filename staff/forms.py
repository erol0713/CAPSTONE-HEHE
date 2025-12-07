from django import forms
from payments.models import ViolationType
from .models import DogRecord, default_adoptable_date
from .models import CaptureRecord


class DogRecordForm(forms.ModelForm):
    penalty_violations = forms.ModelMultipleChoiceField(
        queryset=ViolationType.objects.none(),
        required=False,
        label="Violations / penalties",
        widget=forms.SelectMultiple(attrs={"size": 4}),
        help_text="Hold Ctrl/Cmd to select multiple.",
    )

    class Meta:
        model = DogRecord
        fields = [
            "name",
            "age",
            "status",
            "breed",
            "photo",
            "penalty_violations",
            "penalty_notes",
        ]
        widgets = {
            "penalty_notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_qs = ViolationType.objects.filter(active=True).order_by("name")
        self.fields["penalty_violations"].queryset = active_qs
        if self.instance.pk:
            existing_ids = list(
                self.instance.penalties.values_list("violation_type_id", flat=True)
            )
            if self.instance.penalty_violation_id:
                existing_ids.append(self.instance.penalty_violation_id)
            self.fields["penalty_violations"].initial = existing_ids
        # Only allow creation/editing of dogs that are still available or reclaim in the managed UI
        allowed_statuses = {"available", "reclaim"}
        self.fields["status"].choices = [
            choice for choice in self.fields["status"].choices if choice[0] in allowed_statuses
        ]


class CaptureRecordForm(forms.ModelForm):
    class Meta:
        model = CaptureRecord
        fields = ["dog", "photo", "notes"]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Optional notes about this capture"}),
        }


class RequestCapturePromptForm(forms.Form):
    user_email = forms.EmailField(label="User email")
    dog_name = forms.CharField(max_length=150)
    notes = forms.CharField(widget=forms.Textarea, required=False)
