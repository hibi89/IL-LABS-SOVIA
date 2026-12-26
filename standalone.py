"""Build the offline ML executable without the exchange reader or platform."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo
import sys

VERSION = "1.3.0"
MODULES = ("__init__", "__main__", "core", "adapters", "models", "operations",
           "intake", "feedback", "studio", "planning", "forest", "practice", "review_cli", "support")
ENTRY = """import sys
from sovia_ml.__main__ import main
if sys.argv[1:] == ["--version"]:
    print("IL LABS ML {version}")
elif sys.argv[1:2] == ["review"]:
    from sovia_ml.review_cli import main as review
    sys.exit(review(sys.argv[2:]))
else:
    sys.exit(main(sys.argv[1:]))
"""


def build(destination):
    root = Path(__file__).resolve().parent
    sources = {f"sovia_ml/{name}.py": (root/"sovia_ml"/f"{name}.py").read_text(encoding="utf-8")
               for name in MODULES}
    sources["__main__.py"] = ENTRY.format(version=VERSION)
    with ZipFile(destination,"x") as bundle:
        for path,source in sources.items():
            bundle.writestr(ZipInfo(path),source.encode("utf-8"))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python standalone.py <new-file.pyz>")
    build(sys.argv[1])
