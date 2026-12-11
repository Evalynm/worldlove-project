from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.request_data import InvalidPayload, request_data

from .forms import ContactForm


@require_POST
def submit_enquiry(request):
    try:
        payload = request_data(request)
    except InvalidPayload as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)

    form = ContactForm(payload)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)

    form.save()
    return JsonResponse({"ok": True, "message": "Your message has been sent to WORLD LOVE."}, status=201)
