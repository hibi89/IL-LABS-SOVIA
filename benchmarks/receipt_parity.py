"""Replay independent lists against both engines and check every disposition."""
from benchmarks.parity import compare
from benchmarks.receipts import sample, END
from tests.test_receipts import pairs


def inputs():
    yield from pairs()
    for seed in range(23100,23160):
        for mode in ("clean","random","high","both"):
            raw,ledger,_=sample(seed,mode)
            yield f"{seed}/{mode}",raw,END,None,ledger


if __name__=="__main__":
    raise SystemExit(int(bool(compare(inputs()))))
