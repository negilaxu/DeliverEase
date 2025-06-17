from django import forms
from django.contrib.auth.models import User
from core.models import Customer, Courier, Job, CourierReview

class BasicUserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name')

class BasicCustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ('avatar',)

class JobCreateSetup1Form(forms.ModelForm):
    class Meta:
        model = Job
        fields = ('name', 'description', 'category', 'size', 'quantity', 'photo')

class JobCreateSetup2Form(forms.ModelForm):
    pickup_address = forms.CharField(required=True)
    pickup_name = forms.CharField(required=True)
    pickup_phone = forms.CharField(required=True)

    class Meta:
        model = Job
        fields = ('pickup_address', 'pickup_lat', 'pickup_lng', 'pickup_name', 'pickup_phone')

class JobCreateSetup3Form(forms.ModelForm):
    delivery_address = forms.CharField(required=True)
    delivery_name = forms.CharField(required=True)
    delivery_phone = forms.CharField(required=True)

    class Meta:
        model = Job
        fields = ('delivery_address', 'delivery_lat', 'delivery_lng', 'delivery_name', 'delivery_phone')

class CourierApplicationForm(forms.ModelForm):
    id_image = forms.ImageField(required=False, label="Identification Document")
    id_type = forms.ChoiceField(
        choices=[
            ('passport', 'Passport'),
            ('driving_license', 'Driving License'),
            ('national_id', 'National ID Card')
        ],
        required=False,
        label="ID Document Type"
    )

    class Meta:
        model = Courier
        fields = ['phone_number', 'address', 'vehicle_type', 'license_plate']
        widgets = {
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Your phone number'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Your full address'}),
            'vehicle_type': forms.Select(attrs={'class': 'form-select'}),
            'license_plate': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'If applicable'})
        }

class CourierReviewForm(forms.ModelForm):
    class Meta:
        model = CourierReview
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.RadioSelect(attrs={'class': 'star-rating'}),
            'comment': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Tell us about your experience with this courier'})
        }
