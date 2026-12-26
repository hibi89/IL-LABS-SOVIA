import json
import sys
from pathlib import Path

from . import Invalid, analyze, advise, review_impact

LIMIT = 65536


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise Invalid("duplicate_key")
    return dict(pairs)


def run(raw, route=None):
    if len(raw) > LIMIT:
        return 413, {"error": "payload_too_large"}
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
        schema = data.get("schema") if type(data) is dict else None
        endpoint, handler = "/v1/analyze", analyze
        if schema == "sovia.ops/1":
            endpoint, handler = "/v2/advise", advise
        elif schema == "sovia.review/1":
            endpoint, handler = "/v2/review", review_impact
        if route is not None and route != endpoint:
            raise Invalid("route_schema_mismatch")
        return 200, handler(data)
    except Invalid as ex:
        return 422, {"error": str(ex)}
    except (ValueError, RecursionError):
        return 400, {"error": "invalid_json"}


def main(args):
    if len(args) > 1:
        print("python -m sovia_ml [input.json | -]", file=sys.stderr)
        return 2
    try:
        if not args or args == ["-"]:
            raw = sys.stdin.buffer.read(LIMIT + 1)
        else:
            with Path(args[0]).open("rb") as stream:
                raw = stream.read(LIMIT + 1)
    except OSError:
        print('{"error":"unreadable_input"}')
        return 2
    status, output = run(raw)
    print(json.dumps(output, indent=2, allow_nan=False))
    return 0 if status == 200 else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
