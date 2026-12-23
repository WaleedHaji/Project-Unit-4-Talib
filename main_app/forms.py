from django import forms
from datetime import date
from .models import Profile
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

class ProfileForm(forms.ModelForm):

    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    email = forms.EmailField(required=True)
    starting_level = forms.ChoiceField(
        choices=[
            ('', 'Select your starting level'),
        ] + Profile.STARTING_LEVEL_CHOICES,
        required=True,
        label='Choose your starting level'
    )

    class Meta:
        model = Profile
        fields = ['gender','birth_date','country','profile_picture','starting_level',]

        widgets = {
        'birth_date': forms.SelectDateWidget(
            years=range(date.today().year, 1899, -1),
            empty_label=('Year', 'Month', 'Day')
            ),
        }

    def save(self, commit=True):
        profile = super().save(commit=False)

        user = profile.user

        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']

        if commit:
            user.save()
            profile.save()

        return profile

    
    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        existing_user = User.objects.filter(
            email__iexact=email
        )

        if self.instance.user_id:
            existing_user = existing_user.exclude(
                pk=self.instance.user_id
            )

        if existing_user.exists():
            raise ValidationError(
                "This email address is already registered. "
                "Please use another email address."
            )

        return email