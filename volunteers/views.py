from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.request_data import InvalidPayload, request_data

from .forms import VolunteerApplicationForm


@require_POST
def submit_application(request):
    try:
        payload = request_data(request)
    except InvalidPayload as exc:
        return JsonResponse({"ok": False, "message": str(exc)}, status=400)

    form = VolunteerApplicationForm(payload)
    if not form.is_valid():
        return JsonResponse({"ok": False, "errors": form.errors.get_json_data()}, status=400)

    form.save()
    return JsonResponse({"ok": True, "message": "Thank you. Your volunteer application has been received."}, status=201)
