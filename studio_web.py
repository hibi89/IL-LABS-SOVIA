"""Build a dependency-free local HTML application and never overwrite old builds."""
import base64
from pathlib import Path
import json
import sys

from benchmarks.parity import streams
from benchmarks.receipts import sample as paired_example
from sovia_ml.support import practice_case
from sovia_ml.practice import MODES, END, example


def build(path):
    root=Path(__file__).resolve().parent/"web"
    def read(file):
        return (root/file).read_text(encoding="utf8")
    data={k:base64.b64encode(example(k)).decode("ascii") for k in MODES}
    fewer,receipts,_=paired_example(5500,"high")
    data["gapped"]=base64.b64encode(fewer).decode("ascii")
    data["sparse"]=base64.b64encode(practice_case()).decode("ascii")
    fixtures="const PRACTICE="+json.dumps(data)+"; const PRACTICE_END="+str(END)+";"
    fixtures+=" const RECEIPT_SAMPLE="+json.dumps(base64.b64encode(receipts).decode("ascii"))+";"
    code="const REVIEW_SEEDS="+json.dumps(streams())+";\n"+read("engine.js")+"\n"+read("worker.js")
    html=read("index.html")
    for marker,content in (("STYLE",read("style.css")),("WORKER",code),
                           ("DATA",fixtures),("APP",read("app.js"))):
        if "</script" in content.lower() or html.count("/*"+marker+"*/")!=1:
            raise ValueError("unsafe or missing template slot")
        html=html.replace("/*"+marker+"*/",content)
    with Path(path).open("x",encoding="utf8",newline="\n") as output:
        output.write(html)


if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("python studio_web.py <new-file.html>")
    build(sys.argv[1])
