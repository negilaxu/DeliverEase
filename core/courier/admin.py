from django.contrib import admin
from ..models import Courier
from django.utils import timezone

class CourierAdmin(admin.ModelAdmin):
    list_display = ['user', 'verification_status', 'verified_at']
    list_filter = ['verification_status']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'user__email']
    actions = ['approve_verification', 'reject_verification']

    def approve_verification(self, request, queryset):
        queryset.update(
            verification_status=Courier.VERIFICATION_APPROVED,
            verified_at=timezone.now(),
            rejection_reason=None
        )
        self.message_user(request, f"{queryset.count()} couriers have been verified.")
    approve_verification.short_description = "Approve selected couriers"

    def reject_verification(self, request, queryset):
        # This should ideally use a custom form to collect rejection reasons
        queryset.update(
            verification_status=Courier.VERIFICATION_REJECTED,
            rejection_reason="Document verification failed. Please submit a clearer image."
        )
        self.message_user(request, f"{queryset.count()} courier verifications have been rejected.")
    reject_verification.short_description = "Reject selected couriers"

admin.site.register(Courier, CourierAdmin)
