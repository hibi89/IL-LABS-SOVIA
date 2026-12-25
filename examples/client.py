"""Backend example. Run from checkout root: python examples/client.py cognizant."""
import json
from pathlib import Path
import sys
from urllib.error import URLError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from http.client import HTTPException


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(payload):
    request = Request("http://127.0.0.1:8765/v1/analyze",
                      data=json.dumps(payload, allow_nan=False).encode(),
                      headers={"Content-Type": "application/json"})
    with build_opener(ProxyHandler({}), NoRedirect()).open(request, timeout=3) as reply:
        return json.load(reply)


def preview(payload, read_current, transport=fetch):
    """Read current UI state again after the response, never reuse an old number."""
    try:
        response = transport(payload)
    except (OSError, URLError, HTTPException, ValueError):
        return {"state": "unavailable"}
    fields = ("schema", "case_id", "revision", "profile", "target_week")
    current = read_current()
    if not isinstance(response, dict) or response.get("advisory_only") is not True:
        return {"state": "unavailable"}
    if not current or any(response.get(k) != current.get(k) or current.get(k) != payload[k]
                          for k in fields):
        return {"state": "stale"}
    outlook = response.get("outlook")
    if not isinstance(outlook, dict):
        return {"state": "unavailable"}
    if outlook.get("status") == "insufficient_history":
        return {"state": "insufficient_history"}
    value = outlook.get("forecast")
    if (outlook.get("status") != "estimated" or type(value) not in (int, float)
            or not 0 <= value <= 1_000_000_000):
        return {"state": "unavailable"}
    return {"state": "estimated", "forecast": value}


if __name__ == "__main__":
    files = {p.stem: p for p in Path(__file__).parent.glob("*.json")}
    if len(sys.argv) != 2 or sys.argv[1] not in files:
        raise SystemExit("Choose one: " + ", ".join(sorted(files)))
    selected = json.loads(files[sys.argv[1]].read_bytes())
    print(json.dumps(preview(selected, lambda: selected)))
