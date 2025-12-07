from django import forms
from .models import Payment, Penalty, ViolationType


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ("amount", "method", "reference")


class PenaltyForm(forms.ModelForm):
    class Meta:
        model = Penalty
        fields = ("violation_type", "reason", "amount", "paid")
        widgets = {
            "reason": forms.TextInput(attrs={"placeholder": "Violation or penalty reason"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["amount"].required = False
        self.fields["reason"].required = False
        self.fields["violation_type"].queryset = ViolationType.objects.filter(active=True)
        self.fields["violation_type"].empty_label = "Select violation/offense (optional)"

    def clean(self):
        cleaned_data = super().clean()
        violation_type = cleaned_data.get("violation_type")
        amount = cleaned_data.get("amount")
        reason = cleaned_data.get("reason")

        if violation_type:
            cleaned_data["amount"] = (
                violation_type.amount if amount in (None, "") else amount
            )
            cleaned_data["reason"] = reason or violation_type.name

        if cleaned_data.get("amount") in (None, ""):
            raise forms.ValidationError(
                "Amount is required. Choose a violation or enter a custom amount."
            )

        if not cleaned_data.get("reason"):
            raise forms.ValidationError(
                "Reason is required. Choose a violation or describe the penalty."
            )

        return cleaned_data


class ViolationTypeForm(forms.ModelForm):
    class Meta:
        model = ViolationType
        fields = ("name", "amount", "description", "active")
        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 2, "placeholder": "Optional details for staff reference"}
            )
        }


class PenaltyBulkForm(forms.Form):
    violation_types = forms.ModelMultipleChoiceField(
        queryset=ViolationType.objects.filter(active=True),
        required=True,
        widget=forms.SelectMultiple(attrs={"size": 4}),
        label="Violations / Offenses",
    )
    mark_paid = forms.BooleanField(
        required=False,
        label="Mark as paid",
    )
    reason = forms.CharField(
        required=False,
        max_length=200,
        label="Reason (optional override)",
        widget=forms.TextInput(attrs={"placeholder": "Optional custom reason"}),
    )
    amount = forms.DecimalField(
        required=False,
        max_digits=9,
        decimal_places=2,
        label="Amount (optional override)",
        help_text="Leave blank to use the violation default amount.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["violation_types"].help_text = "Hold Ctrl/Cmd to select multiple."

    def clean(self):
        cleaned = super().clean()
        violations = cleaned.get("violation_types")
        amount = cleaned.get("amount")
        reason = cleaned.get("reason")
        if not cleaned.get("violation_types"):
            raise forms.ValidationError("Select at least one violation/offense.")
        if violations:
            cleaned["amount"] = amount
            cleaned["reason"] = reason
        return cleaned
