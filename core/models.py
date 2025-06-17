import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.
class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='customer/avatars/', blank=True, null=True)
    phone_number = models.CharField(max_length=50, blank=True)
    stripe_customer_id = models.CharField(max_length=255, blank=True, null=True)
    stripe_payment_method_id = models.CharField(max_length=255, blank=True, null=True)
    stripe_card_last4 = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return self.user.get_full_name()

class Courier(models.Model):
    VEHICLE_BICYCLE = 'bicycle'
    VEHICLE_MOTORCYCLE = 'motorcycle'
    VEHICLE_CAR = 'car'
    VEHICLE_VAN = 'van'

    VEHICLE_CHOICES = [
        (VEHICLE_BICYCLE, 'Bicycle'),
        (VEHICLE_MOTORCYCLE, 'Motorcycle'),
        (VEHICLE_CAR, 'Car'),
        (VEHICLE_VAN, 'Van'),
    ]

    VERIFICATION_NOT_SUBMITTED = 'not_submitted'
    VERIFICATION_PENDING = 'pending'
    VERIFICATION_APPROVED = 'approved'
    VERIFICATION_REJECTED = 'rejected'

    VERIFICATION_CHOICES = (
        (VERIFICATION_NOT_SUBMITTED, 'Not Submitted'),
        (VERIFICATION_PENDING, 'Pending'),
        (VERIFICATION_APPROVED, 'Approved'),
        (VERIFICATION_REJECTED, 'Rejected'),
    )

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    profile_photo = models.ImageField(upload_to='couriers/profiles/', null=True, blank=True)
    bio = models.TextField(blank=True)
    languages = models.CharField(max_length=100, blank=True, help_text="Languages spoken, comma separated")
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    vehicle_type = models.CharField(max_length=20, choices=VEHICLE_CHOICES, blank=True, null=True)
    license_plate = models.CharField(max_length=20, blank=True, null=True)
    lat = models.FloatField(default=0)
    lng = models.FloatField(default=0)
    updated_at = models.DateTimeField(auto_now=True)
    paypal_email = models.EmailField(max_length=255, blank=True)
    fcm_token = models.TextField(blank=True, null=True)

    # Verification fields
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_CHOICES, default=VERIFICATION_NOT_SUBMITTED)
    id_document = models.FileField(upload_to='courier/verification/', blank=True, null=True)
    rejection_reason = models.TextField(blank=True, null=True)
    verified_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.user.get_full_name()

    @property
    def is_verified(self):
        return self.verification_status == self.VERIFICATION_APPROVED

    @property
    def average_rating(self):
        ratings = self.reviews.all().values_list('rating', flat=True)
        return round(sum(ratings) / len(ratings), 1) if ratings else 0

    @property
    def total_ratings(self):
        return self.reviews.count()

    def is_profile_complete(self):
        # Check if courier profile has all required fields to proceed with verification
        required_fields = ['phone_number', 'address', 'vehicle_type']

        for field in required_fields:
            if not getattr(self, field):
                return False

        # Check if the courier has submitted verification documents
        if self.verification_status == self.VERIFICATION_NOT_SUBMITTED:
            return False

        return True

class Category(models.Model):
    slug = models.CharField(max_length=255, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    image = models.ImageField(upload_to='category/images/', blank=True, null=True)

    def __str__(self):
        return self.name

class Job(models.Model):
    SMALL_SIZE = "small"
    MEDIUM_SIZE = "medium"
    LARGE_SIZE = "large"
    SIZES = (
        (SMALL_SIZE, "Small"),
        (MEDIUM_SIZE, "Medium"),
        (LARGE_SIZE, "Large")
    )

    CREATING_STATUS = "creating"
    PROCESSING_STATUS = "processing"
    PICKING_STATUS = "picking"
    DELIVERING_STATUS = "delivering"
    COMPLETED_STATUS = "completed"
    CANCELLED_STATUS = "cancelled"

    DELIVERED_STATUS = "delivered"
    DISPUTED_STATUS = "disputed"

    # statuses choices
    STATUSES = (
        (CREATING_STATUS, "Creating"),
        (PROCESSING_STATUS, "Processing"),
        (PICKING_STATUS, "Picking"),
        (DELIVERING_STATUS, "Delivering"),
        (DELIVERED_STATUS, "Delivered"),
        (COMPLETED_STATUS, "Completed"),
        (CANCELLED_STATUS, "Cancelled"),
        (DISPUTED_STATUS, "Disputed"),
    )

    # STEP 1
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    courier = models.ForeignKey(Courier, on_delete=models.CASCADE, blank=True, null=True)
    name = models.CharField(max_length=255)
    description = models.CharField(max_length=255)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, blank=True, null=True)
    size = models.CharField(max_length=25, choices=SIZES, default=MEDIUM_SIZE)
    quantity = models.IntegerField(default=1)
    photo = models.ImageField(upload_to='job/photos/', blank=True, null=True)
    status = models.CharField(max_length=25, choices=STATUSES, default=CREATING_STATUS)
    created_at = models.DateTimeField(auto_now_add=True)

    # STEP 2
    pickup_address = models.CharField(max_length=255, blank=True)
    pickup_lat = models.FloatField(default=0)
    pickup_lng = models.FloatField(default=0)
    pickup_name = models.CharField(max_length=255, blank=True)
    pickup_phone = models.CharField(max_length=50, blank=True)

    # STEP 3
    delivery_address = models.CharField(max_length=255, blank=True)
    delivery_lat = models.FloatField(default=0)
    delivery_lng = models.FloatField(default=0)
    delivery_name = models.CharField(max_length=255, blank=True)
    delivery_phone = models.CharField(max_length=50, blank=True)

    # STEP 4
    duration = models.IntegerField(default=0)
    distance = models.FloatField(default=0)
    price = models.FloatField(default=0)

    # Extra Info
    pickup_photo = models.ImageField(upload_to='job/pickup_photos/', blank=True, null=True)
    picked_at = models.DateTimeField(blank=True, null=True)

    delivery_photo = models.ImageField(upload_to='job/delivery_photos/', blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)
    dispute_reason = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class Transaction(models.Model):
    IN_STATUS = "in"
    OUT_STATUS = "out"
    STATUSES = (
        (IN_STATUS, 'In'),
        (OUT_STATUS, 'Out'),
    )
    stripe_payment_intent_id = models.CharField(max_length=255, unique=True)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    amount = models.FloatField(default=0)
    status = models.CharField(max_length=20, choices=STATUSES, default=IN_STATUS)
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.stripe_payment_intent_id

class CourierLocation(models.Model):
    courier = models.OneToOneField(Courier, on_delete=models.CASCADE, related_name='location')
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    accuracy = models.FloatField(default=0)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Location for {self.courier}"

class CourierReview(models.Model):
    courier = models.ForeignKey('Courier', on_delete=models.CASCADE, related_name='reviews')
    customer = models.ForeignKey('Customer', on_delete=models.CASCADE)
    job = models.ForeignKey('Job', on_delete=models.CASCADE)
    rating = models.IntegerField(
        choices=[(1, '1'), (2, '2'), (3, '3'), (4, '4'), (5, '5')],
        default=5
    )
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('customer', 'job')  # One review per job
        ordering = ['-created_at']
