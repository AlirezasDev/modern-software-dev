"""Unit tests for week6/scripts/parse_evidence.py against app/contracts/evidence.md rules."""

from __future__ import annotations

import gzip
import importlib.util
import json
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "parse_evidence",
    Path(__file__).resolve().parents[1] / "scripts" / "parse_evidence.py",
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
parse_incident_dir = _MOD.parse_incident_dir


def test_parse_evidence_handles_all_formats_corruption_and_prefix_resolution(tmp_path: Path):
    # 1. api.ndjson: 1 valid + 1 corrupted JSON line
    (tmp_path / "api.ndjson").write_text(
        json.dumps(
            {
                "ts": "2026-10-12T08:14:07Z",
                "svc": "api",
                "msg": "event.accepted",
                "event": "evt_100",
                "merchant": "m_maple",
                "amount_minor": 1250,
                "currency": "USD",
            }
        )
        + "\n{truncated json\n",
        encoding="utf-8",
    )

    # 2. router.log: 1 valid + 1 truncated key= line
    (tmp_path / "router.log").write_text(
        "2026-10-12T08:14:07Z level=info msg=delivery.created delivery=dlv_abcdef123456 event=evt_100 endpoint=ep_9\n"
        "2026-10-12T08:14:08Z level=info msg=delivery.created delivery=\n",
        encoding="utf-8",
    )

    # 3. worker.jsonl.gz: 1 valid + 1 corrupted line
    with gzip.open(tmp_path / "worker.jsonl.gz", "wt", encoding="utf-8") as f:
        f.write(json.dumps({"t": 1791792847, "delivery": "dlv_abcdef123456", "status": 200}) + "\n")
        f.write('{"t": 1791792848, "broken\n')

    # 4. egress.log: 1 valid + 1 truncated line
    (tmp_path / "egress.log").write_text(
        "2026-10-12T08:14:07Z egress POST https://hooks.merchant.example/hooks/ep_9 200 webhook-id=dlv_abcdef123456 attempt=att_1 event=evt_100 bytes=174\n"
        "2026-10-12T08:14:08Z egress POST https://hooks.merchant.example/hooks/ep_9 200 webhook-id=dlv_2 att\n",
        encoding="utf-8",
    )

    # 5. merchant_export.csv: 1 valid row with truncated webhook_id prefix + 1 short row (< 7 cols)
    (tmp_path / "merchant_export.csv").write_text(
        "received_at,webhook_id,event_id,type,amount,currency,http_status\n"
        '10/12/2026 09:14,dlv_abcdef,evt_100,payment.captured,"1,250.00",USD,200\n'
        "10/12/2026 09:15,dlv_short,evt_101\n",
        encoding="utf-8",
    )

    summary = parse_incident_dir(tmp_path)
    assert summary["skipped_rows"] == 5
    assert summary["counts"]["events"] == 1
    assert summary["counts"]["deliveries"] == 1
    assert summary["deliveries"]["dlv_abcdef123456"]["egress_statuses"] == [200]
    assert summary["deliveries"]["dlv_abcdef123456"]["worker_statuses"] == [200]
    assert summary["merchant_rows"][0]["resolved_delivery_id"] == "dlv_abcdef123456"
    assert summary["merchant_rows"][0]["amount_minor"] == 125000
