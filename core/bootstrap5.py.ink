from django import template
from django_bootstrap5.templatetags.django_bootstrap5 import (
    bootstrap_css, 
    bootstrap_javascript, 
    bootstrap_form,
    bootstrap_field,
    bootstrap_formset,
    bootstrap_messages
)

register = template.Library()

# Register the django_bootstrap5 tags properly
register.inclusion_tag('django_bootstrap5/bootstrap_css.html', takes_context=True)(bootstrap_css)
register.inclusion_tag('django_bootstrap5/bootstrap_javascript.html', takes_context=True)(bootstrap_javascript)
register.inclusion_tag('django_bootstrap5/bootstrap_form.html', takes_context=True)(bootstrap_form)
register.inclusion_tag('django_bootstrap5/bootstrap_field.html', takes_context=True)(bootstrap_field)
register.inclusion_tag('django_bootstrap5/bootstrap_formset.html', takes_context=True)(bootstrap_formset)
register.inclusion_tag('django_bootstrap5/bootstrap_messages.html', takes_context=True)(bootstrap_messages)