from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from core.models import Courier

class SignUpForm(UserCreationForm):
    email= forms.EmailField(max_length=254,)
    first_name= forms.CharField(max_length=30,)
    last_name= forms.CharField(max_length=30,)

    class Meta:
        model= User
        fields= ('email', 'first_name', 'last_name', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email=email):
            raise ValidationError("This email address already exists.")
        return email

class CourierApplicationForm(forms.ModelForm):
    id_image = forms.FileField(
        required=False,
        label="ID Document",
        widget=forms.FileInput(attrs={'accept': 'image/*,.pdf'})
    )

    class Meta:
        model = Courier
        fields = ['phone_number', 'address', 'vehicle_type', 'license_plate']
        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Your full address'}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'license_plate': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'If applicable'}),
        }
