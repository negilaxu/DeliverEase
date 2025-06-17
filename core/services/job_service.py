from ..models import Job, Customer, Courier
from django.utils import timezone

class JobService:
    @staticmethod
    def create_job(customer, data):
        job = Job.objects.create(
            customer=customer,
            name=data.get('name'),
            description=data.get('description'),
            size=data.get('size', Job.MEDIUM_SIZE),
            quantity=data.get('quantity', 1),
            photo=data.get('photo'),
            status=Job.CREATING_STATUS
        )
        return job

    @staticmethod
    def update_job_status(job, new_status, courier=None):
        job.status = new_status
        if courier:
            job.courier = courier

        if new_status == Job.PICKING_STATUS:
            job.picked_at = timezone.now()
        elif new_status == Job.DELIVERED_STATUS:
            job.delivered_at = timezone.now()

        job.save()
        return job

    @staticmethod
    def calculate_price(job):
        # Add your pricing logic here
        base_price = 10.0
        size_multiplier = {
            Job.SMALL_SIZE: 1.0,
            Job.MEDIUM_SIZE: 1.5,
            Job.LARGE_SIZE: 2.0
        }
        return base_price * size_multiplier.get(job.size, 1.0) * job.quantity
