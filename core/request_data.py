import json


class InvalidPayload(ValueError):
    pass


def request_data(request):
    if request.content_type != "application/json":
        return request.POST
    try:
        payload = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InvalidPayload("Please send valid form data.") from exc
    if not isinstance(payload, dict):
        raise InvalidPayload("Please send valid form data.")
    return payload
