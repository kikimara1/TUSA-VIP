"""Public NPD register. A positive response is not proof of identity."""
from datetime import datetime, timedelta, timezone

import requests

URL = 'https://statusnpd.nalog.ru/api/v1/tracker/taxpayer_status'
MOSCOW = timezone(timedelta(hours=3))


def day(stamp):
    return datetime.fromtimestamp(stamp/1000, MOSCOW).date().isoformat()


def lookup(inn, date):
    try:
        result = requests.post(URL, json={'inn':inn, 'requestDate':date},
                               allow_redirects=False, timeout=(3,6))
        if result.status_code==200:
            payload = result.json()
            if isinstance(payload,dict) and type(payload.get('status')) is bool:
                return 'yes' if payload['status'] else 'no'
    except (requests.RequestException, ValueError):
        pass
    return 'unknown'
