from urllib.parse import quote

from django import template
from django.utils import timezone

register = template.Library()


@register.simple_tag
def whatsapp_url(phone, message=""):
    """
    Build a WhatsApp click-to-chat link for a Bangladeshi number.
    Usage: {% whatsapp_url donor.phone "Hello" %}
    """
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if digits.startswith("0"):
        digits = "88" + digits
    url = f"https://wa.me/{digits}"
    if message:
        url += "?text=" + quote(message)
    return url


@register.simple_tag
def help_message(blood_request=None, blood_group=""):
    """
    Pre-filled text for a WhatsApp message to a donor.
    Usage: {% help_message blood_request as msg %} or {% help_message None "A+" as msg %}
    """
    if blood_request:
        needed_by = timezone.localtime(blood_request.needed_by)
        return (
            f"Assalamu Alaikum. {blood_request.bags_needed} bag(s) of {blood_request.blood_group} blood "
            f"are needed for {blood_request.patient_name} at {blood_request.hospital_name}, "
            f"{blood_request.area}, by {needed_by:%d %b, %I:%M %p}. "
            f"Can you help? Contact: {blood_request.contact_name} {blood_request.contact_phone}. "
            f"(via Blood Emergency Finder)"
        )
    return (
        f"Assalamu Alaikum. I found you on Blood Emergency Finder. "
        f"We urgently need {blood_group} blood. Are you able to donate?"
    )


@register.simple_tag(takes_context=True)
def url_with_page(context, page_number):
    """Pagination link that keeps the current filters (uses `querystring` from the view)."""
    querystring = context.get("querystring", "")
    if querystring:
        return f"?{querystring}&page={page_number}"
    return f"?page={page_number}"


@register.filter
def group_badge(blood_group):
    """CSS class for a blood group badge (negative groups are rarer, shown darker)."""
    return "badge-blood-neg" if str(blood_group).endswith("-") else "badge-blood-pos"
