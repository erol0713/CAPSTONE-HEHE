from django import forms
from staff.models import DogRecord
from .models import AdoptionRequest, ReclaimRequest


class AdoptionRequestForm(forms.ModelForm):
    class Meta:
        model = AdoptionRequest
        fields = ["dog", "message"]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 3, "placeholder": "Share why you'd like to adopt"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["dog"].queryset = DogRecord.objects.filter(status="available").order_by("name")
        self.fields["dog"].empty_label = "Select a dog to adopt"
        self.fields["dog"].widget.attrs.update({"class": "form-select"})
        self.fields["message"].widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.user:
            instance.user = self.user
        if commit:
            instance.save()
        return instance


class ReclaimRequestForm(forms.ModelForm):
    class Meta:
        model = ReclaimRequest
        fields = ["message"]
        widgets = {
            "message": forms.Textarea(
                attrs={"rows": 2, "placeholder": "Optional note to staff about reclaiming your dog"}
            ),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        self.dog = kwargs.pop("dog", None)
        super().__init__(*args, **kwargs)
        self.fields["message"].widget.attrs.update({"class": "form-control"})

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.user:
            instance.user = self.user
        if self.dog:
            instance.dog = self.dog
        if commit:
            instance.save()
        return instance
