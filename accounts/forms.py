from django import forms
from django.contrib.auth.models import User
from .models import UserProfile

class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"placeholder": " ", "autocomplete": "username"}),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"placeholder": " ", "autocomplete": "current-password"}
        )
    )

class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"placeholder": " ", "autocomplete": "new-password"}
        )
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"placeholder": " ", "autocomplete": "new-password"}
        )
    )

    class Meta:
        model = User
        fields = ('username', 'email', 'password')
        widgets = {
            "username": forms.TextInput(
                attrs={"placeholder": " ", "autocomplete": "username"}
            ),
            "email": forms.EmailInput(
                attrs={"placeholder": " ", "autocomplete": "email"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ensure placeholder remains for floating labels
        for name in ["username", "email", "password", "confirm_password"]:
            if name in self.fields:
                self.fields[name].widget.attrs.setdefault("placeholder", " ")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('password') != cleaned.get('confirm_password'):
            raise forms.ValidationError('Passwords do not match')
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user

class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = (
            'full_name',
            'address_line',
            'city',
            'province',
            'postal_code',
            'phone_number',
            'avatar',
        )
        widgets = {
            'full_name': forms.TextInput(attrs={'placeholder': 'Full name', 'class': 'form-control'}),
            'address_line': forms.TextInput(attrs={'placeholder': 'Street, barangay', 'class': 'form-control'}),
            'city': forms.TextInput(attrs={'placeholder': 'City/Municipality', 'class': 'form-control'}),
            'province': forms.TextInput(attrs={'placeholder': 'Province', 'class': 'form-control'}),
            'postal_code': forms.TextInput(attrs={'placeholder': 'Zip/Postal code', 'class': 'form-control'}),
            'phone_number': forms.TextInput(attrs={'placeholder': 'Mobile number', 'class': 'form-control'}),
            'avatar': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class StaffCreateForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("username", "email", "password")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("password") != cleaned.get("confirm_password"):
            raise forms.ValidationError("Passwords do not match")
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = True
        user.is_active = True
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user
