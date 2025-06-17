from functools import wraps
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages

def courier_verification_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            courier = request.user.courier
            if courier.verification_status != courier.VERIFICATION_APPROVED:
                messages.warning(request, "You need to verify your identity before accessing this feature.")
                if courier.verification_status == courier.VERIFICATION_PENDING:
                    return redirect(reverse('courier:verification_status'))
                else:
                    return redirect(reverse('courier:verification'))
        except:
            messages.error(request, "You do not have a courier profile.")
            return redirect(reverse('courier:home'))

        return view_func(request, *args, **kwargs)
    return wrapper
