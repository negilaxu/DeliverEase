from django import forms
from core.models import Courier

class CourierProfileForm(forms.ModelForm):
    class Meta:
        model = Courier
        fields = ('phone_number', 'address', 'vehicle_type', 'license_plate', 'bio', 'languages')
        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your phone number'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Your full address'}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'license_plate': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'If applicable'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Tell customers about yourself'}),
            'languages': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Languages you speak (e.g. English, Spanish, etc.)'}),
        }

class PayoutForm(forms.ModelForm):
    class Meta:
        model = Courier
        fields = ('paypal_email',)

class CourierVerificationForm(forms.ModelForm):
    class Meta:
        model = Courier
        fields = ('id_document',)
        widgets = {
            'id_document': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,.pdf'
            })
        }
