"""Exchange offline JSON files only. Never overwrite a previous event."""
import argparse
import json
from pathlib import Path
import sys
from .reader import inspect, load


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    emit = sub.add_parser("emit")
    for key in ("request", "event", "run", "build", "output"):
        emit.add_argument(key)
    read = sub.add_parser("read")
    read.add_argument("expected")
    read.add_argument("now", type=int)
    read.add_argument("records", nargs="*")
    sub.add_parser("audit").add_argument("cohort")
    args = parser.parse_args()
    try:
        if args.command == "audit":
            from .audit import audit, load_cohort
            result = audit(load_cohort(args.cohort))
            print(json.dumps(result,allow_nan=False))
            return 0 if result["status"] in ("review","no_alert") else 2
        if args.command == "emit":
            from .export import prediction
            result = prediction(load(args.request), args.event, args.run, args.build)
            body = json.dumps(result, allow_nan=False, indent=2)
            with Path(args.output).open("x", encoding="utf-8") as out:
                out.write(body+"\n")
            return 0
        if len(args.records) > 128:
            raise ValueError()
        result = inspect([load(p) for p in args.records],load(args.expected),args.now)
        print(json.dumps(result,allow_nan=False))
        return 0 if result["status"] in ("preview","abstained") else 2
    except (OSError, ValueError, RecursionError):
        print('{"status":"quarantined","verification":"unknown","deployment":"hold"}')
        return 2


if __name__ == "__main__":
    sys.exit(main())
