"""Offline smoke demo. Execute at the checkout root with python -m sovia_ml.demo."""
from pathlib import Path
import json

from . import analyze


def main():
    base = Path(__file__).resolve().parents[1] / "examples"
    print("SOVIA ML v1 | synthetic weekly counts | advisory only")
    for name in ("cognizant", "nebius", "machine-age", "twilio", "arbitrum", "traceback", "twin"):
        req = json.loads((base / (name + ".json")).read_bytes())
        result = analyze(req)
        out = result["outlook"]
        print(f"{name:12} {result['metric']:20} {out['forecast']:7.2f}  "
              f"shadow={out['challenger']['model']}  anomaly={out['anomaly']['flag']}")
        if name == "cognizant":
            print("  known distinct:", result["known_distinct"])
            print("  evidence gaps:", result["evidence_gap"])
        if name == "nebius":
            print("  replay (threshold, reviews, extra minutes):",
                  [(r["threshold"], r["reviews"], r["delta_minutes"]) for r in result["replay"]])
        print("  forecast - capacity (floor 0):",
              {s["id"]:s["point_gap"] for s in out["scenarios"]})


if __name__ == "__main__":
    main()
