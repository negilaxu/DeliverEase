import os
import tempfile
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from core.models import Courier, Job
from django.http import HttpResponse
from fpdf import FPDF
from django.contrib import messages
from django.urls import reverse
from django.shortcuts import render, redirect
from django.template.loader import get_template
from core.courier.decorators import courier_verification_required
from django.utils import timezone

def render_to_pdf(template_src, context_dict={}):
    """Render a simple PDF using fpdf2. This replaces xhtml2pdf to avoid Windows build issues.

    Note: This implementation does not render HTML templates. It creates a basic
    text-based receipt using the provided context. Adjust as needed.
    """
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)

    # Title
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.cell(0, 10, txt="DeliverEase Receipt", ln=True, align="C")
    pdf.set_font("Helvetica", size=12)
    pdf.ln(4)

    # Basic fields depending on context
    job = context_dict.get("job")
    if job:
        pdf.cell(0, 8, txt=f"Job ID: {job.id}", ln=True)
        pdf.cell(0, 8, txt=f"Title: {getattr(job, 'name', 'N/A')}", ln=True)
        pdf.cell(0, 8, txt=f"Price: {getattr(job, 'price', 'N/A')}", ln=True)
        customer = getattr(job, 'customer', None)
        courier = getattr(job, 'courier', None)
        if customer and getattr(customer, 'user', None):
            pdf.cell(0, 8, txt=f"Customer: {customer.user.get_full_name() or customer.user.username}", ln=True)
        if courier and getattr(courier, 'user', None):
            pdf.cell(0, 8, txt=f"Courier: {courier.user.get_full_name() or courier.user.username}", ln=True)

    # Extra receipt details
    if "courier_earnings" in context_dict:
        pdf.cell(0, 8, txt=f"Courier earnings: {context_dict['courier_earnings']}", ln=True)
    if "platform_fee" in context_dict:
        pdf.cell(0, 8, txt=f"Platform fee: {context_dict['platform_fee']}", ln=True)
    if "today" in context_dict:
        pdf.cell(0, 8, txt=f"Date: {context_dict['today']}", ln=True)

    # Output bytes
    pdf_bytes = pdf.output(dest="S").encode("latin1")
    return pdf_bytes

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
