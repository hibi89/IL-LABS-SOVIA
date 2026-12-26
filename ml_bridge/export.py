"""The only module depending on the ML engine. Never emits test plans or verdicts."""
from sovia_ml import advise
from .reader import VERSION, TARGET, validate


def prediction(request, event_id, run_id, build_ref):
    r = advise(request)
    if r["task"] != "nebius" or r["reason"] == "expired":
        raise ValueError("unsupported_or_expired")
    expected = dict(event_id=event_id, run_id=run_id, build_ref=build_ref,
                    case_id=r["case_id"], tenant_alias=r["org"], observed_at=r["observed_at"],
                    source_kind=r["source"], input_version=r["revision"], policy_version=r["policy"])
    record = dict(expected, schema_version=VERSION, model_version=r["model_version"],
                  feature_cutoff=r["fit_before"], target=TARGET, baseline=r["baseline"],
                  estimate=r["candidate"], unit=r["unit"], expires_at=r["expires_at"],
                  abstain_reason=r["reason"])
    validate(record, expected)
    return record
