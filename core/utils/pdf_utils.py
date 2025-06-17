import os
import tempfile
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from core.models import Courier, Job
from django.http import HttpResponse
from xhtml2pdf import pisa
from django.contrib import messages
from django.urls import reverse
from django.shortcuts import render, redirect
from django.template.loader import get_template
from core.courier.decorators import courier_verification_required
from django.utils import timezone

def render_to_pdf(template_src, context_dict={}):
    template = get_template(template_src)
    html = template.render(context_dict)
    result = tempfile.NamedTemporaryFile(delete=False)

    pdf_status = pisa.CreatePDF(html, dest=result)

    if pdf_status.err:
        return HttpResponse('PDF generation error')

    result.close()
    with open(result.name, 'rb') as f:
        pdf = f.read()

    os.unlink(result.name)  # Delete the temporary file
    return pdf

@login_required(login_url="/sign-in/?next=/customer/")
def customer_receipt_preview(request, job_id):
    """Preview receipt for the customer"""
    job = get_object_or_404(Job, id=job_id, customer=request.user.customer)

    if job.status != Job.COMPLETED_STATUS:
        messages.error(request, "Receipt is only available for completed jobs.")
        return redirect(reverse('customer:job', args=[job_id]))

    context = {
        'job': job,
        'today': timezone.now(),
        'receipt_type': 'Customer',
        'download_url': reverse('customer:receipt_download', args=[job_id])
    }

    return render(request, 'bills/customer_receipt_preview.html', context)

@login_required(login_url="/sign-in/?next=/customer/")
def customer_receipt_download(request, job_id):
    """Download receipt PDF for the customer"""
    job = get_object_or_404(Job, id=job_id, customer=request.user.customer)

    if job.status != Job.COMPLETED_STATUS:
        messages.error(request, "Receipt is only available for completed jobs.")
        return redirect(reverse('customer:job', args=[job_id]))

    data = {
        'job': job,
        'today': timezone.now(),
    }

    pdf = render_to_pdf('bills/customer_receipt.html', data)

    response = HttpResponse(pdf, content_type='application/pdf')
    filename = f"customer_receipt_{job_id}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    return response

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def courier_receipt_preview(request, job_id):
    """Preview receipt for the courier"""
    job = get_object_or_404(Job, id=job_id, courier=request.user.courier)

    if job.status != Job.COMPLETED_STATUS:
        messages.error(request, "Receipt is only available for completed jobs.")
        return redirect(reverse('courier:job', args=[job_id]))

    # Calculate earnings (80% of job price)
    courier_earnings = round(job.price * 0.8, 2)
    platform_fee = round(job.price * 0.2, 2)

    context = {
        'job': job,
        'today': timezone.now(),
        'courier_earnings': courier_earnings,
        'platform_fee': platform_fee,
        'receipt_type': 'Courier',
        'download_url': reverse('courier:receipt_download', args=[job_id])
    }

    return render(request, 'bills/courier_receipt_preview.html', context)

@login_required(login_url="/sign-in/?next=/courier/")
@courier_verification_required
def courier_receipt_download(request, job_id):
    """Download receipt PDF for the courier"""
    job = get_object_or_404(Job, id=job_id, courier=request.user.courier)

    if job.status != Job.COMPLETED_STATUS:
        messages.error(request, "Receipt is only available for completed jobs.")
        return redirect(reverse('courier:job', args=[job_id]))

    # Calculate earnings (80% of job price)
    courier_earnings = round(job.price * 0.8, 2)
    platform_fee = round(job.price * 0.2, 2)

    data = {
        'job': job,
        'today': timezone.now(),
        'courier_earnings': courier_earnings,
        'platform_fee': platform_fee,
    }

    pdf = render_to_pdf('bills/courier_receipt.html', data)

    response = HttpResponse(pdf, content_type='application/pdf')
    filename = f"courier_receipt_{job_id}.pdf"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    return response
