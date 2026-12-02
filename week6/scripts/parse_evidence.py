#!/usr/bin/env python3
"""Deterministic, zero-token Switchyard incident evidence parser.

Implements the exact log-collection and corruption rules in `app/contracts/evidence.md`:
- `api.ndjson`: JSON lines (invalid JSON -> corrupted row)
- `router.log`: key=value lines (truncated/missing value -> corrupted row)
- `worker.jsonl.gz`: gzipped JSON lines (invalid JSON -> corrupted row)
- `egress.log`: space-separated proxy lines (truncated/missing value -> corrupted row)
- `merchant_export.csv`: 7-column CSV (< 7 columns -> corrupted row; truncated webhook_id prefix resolution)
- `snapshots/router-*.json`: router state snapshots

Counts every corrupted row in `skipped_rows` (including duplicates), deduplicates valid
records from log-shipper replays, and outputs a compact JSON summary for downstream scripts.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
import shlex
import sys
from pathlib import Path
from typing import Any

KV_TOKEN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*=.+$")


def _parse_kv_line(line: str) -> dict[str, str] | None:
    """Parse a space-delimited log line containing key=value tokens. Returns None if truncated."""
    stripped = line.strip()
    if not stripped:
        return {}
    if stripped.endswith("="):
        return None
    try:
        tokens = shlex.split(stripped)
    except ValueError:
        return None
    if len(tokens) < 2:
        return None

    parsed: dict[str, str] = {"ts": tokens[0]}
    for tok in tokens[1:]:
        if "=" in tok:
            k, _, v = tok.partition("=")
            if not k or not v:
                return None
            parsed[k] = v
        else:
            # Bare trailing fragment with no '=' after key=value pairs indicates a truncated write
            if len(parsed) > 1 and not tok.isdigit() and tok not in {"egress", "POST", "GET"} and not tok.startswith("http"):
                return None
    return parsed


def _parse_major_to_minor(amount_str: str) -> int | None:
    cleaned = amount_str.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        if "." in cleaned:
            whole, frac = cleaned.split(".", 1)
            frac = (frac + "00")[:2]
            return int(whole) * 100 + int(frac)
        return int(cleaned) * 100
    except ValueError:
        return None


def parse_incident_dir(incident_dir: Path) -> dict[str, Any]:
    skipped_rows = 0
    events: dict[str, dict[str, Any]] = {}
    deliveries: dict[str, dict[str, Any]] = {}
    egress_statuses: dict[str, set[int]] = {}
    worker_statuses: dict[str, set[int]] = {}
    merchant_rows: list[dict[str, Any]] = []
    snapshots_count = 0

    # 1. api.ndjson
    api_file = incident_dir / "api.ndjson"
    if api_file.exists():
        for raw in api_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw.strip():
                continue
            try:
                rec = json.loads(raw)
                if not isinstance(rec, dict):
                    skipped_rows += 1
                    continue
            except json.JSONDecodeError:
                skipped_rows += 1
                continue
            evt_id = rec.get("event") or rec.get("event_id")
            if evt_id:
                existing = events.setdefault(evt_id, {})
                existing.update({k: v for k, v in rec.items() if v is not None})

    # 2. router.log
    router_file = incident_dir / "router.log"
    if router_file.exists():
        for raw in router_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw.strip():
                continue
            parsed = _parse_kv_line(raw)
            if parsed is None:
                skipped_rows += 1
                continue
            dlv_id = parsed.get("delivery")
            if dlv_id:
                d = deliveries.setdefault(dlv_id, {"delivery_id": dlv_id})
                if "event" in parsed:
                    d["event_id"] = parsed["event"]
                if "endpoint" in parsed:
                    d["endpoint_id"] = parsed["endpoint"]

    # 3. worker.jsonl.gz
    worker_file = incident_dir / "worker.jsonl.gz"
    if worker_file.exists():
        with gzip.open(worker_file, "rt", encoding="utf-8", errors="replace") as f:
            for raw in f:
                if not raw.strip():
                    continue
                try:
                    rec = json.loads(raw)
                    if not isinstance(rec, dict):
                        skipped_rows += 1
                        continue
                except json.JSONDecodeError:
                    skipped_rows += 1
                    continue
                dlv_id = rec.get("delivery")
                status_val = rec.get("status")
                if dlv_id and isinstance(status_val, int):
                    worker_statuses.setdefault(dlv_id, set()).add(status_val)

    # 4. egress.log
    egress_file = incident_dir / "egress.log"
    if egress_file.exists():
        for raw in egress_file.read_text(encoding="utf-8", errors="replace").splitlines():
            if not raw.strip():
                continue
            parsed = _parse_kv_line(raw)
            if parsed is None:
                skipped_rows += 1
                continue
            tokens = raw.strip().split()
            dlv_id = parsed.get("webhook-id")
            evt_id = parsed.get("event")
            ep_match = re.search(r"/(ep_[A-Za-z0-9_-]+)", raw)
            if dlv_id:
                d = deliveries.setdefault(dlv_id, {"delivery_id": dlv_id})
                if evt_id:
                    d.setdefault("event_id", evt_id)
                if ep_match:
                    d.setdefault("endpoint_id", ep_match.group(1))
                if len(tokens) >= 5 and tokens[4].isdigit():
                    egress_statuses.setdefault(dlv_id, set()).add(int(tokens[4]))

    # 5. merchant_export.csv
    csv_file = incident_dir / "merchant_export.csv"
    if csv_file.exists():
        with csv_file.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            if header:
                for row in reader:
                    if not row or all(not c.strip() for c in row):
                        continue
                    if len(row) < 7:
                        skipped_rows += 1
                        continue
                    received_at, wh_id, evt_id, ev_type, amount, currency, http_status = row[:7]
                    merchant_rows.append(
                        {
                            "received_at": received_at.strip(),
                            "webhook_id_prefix": wh_id.strip(),
                            "event_id": evt_id.strip(),
                            "type": ev_type.strip(),
                            "amount_minor": _parse_major_to_minor(amount),
                            "currency": currency.strip(),
                            "http_status": int(http_status) if http_status.strip().isdigit() else None,
                        }
                    )

    # Resolve truncated webhook_id prefixes from merchant_export.csv
    known_dlvs = list(deliveries.keys())
    for row in merchant_rows:
        prefix = row["webhook_id_prefix"]
        matches = [d for d in known_dlvs if d.startswith(prefix)]
        row["resolved_delivery_id"] = matches[0] if len(matches) == 1 else prefix

    # 6. snapshots/
    snap_dir = incident_dir / "snapshots"
    if snap_dir.is_dir():
        for snap in sorted(snap_dir.glob("router-*.json")):
            snapshots_count += 1
            try:
                data = json.loads(snap.read_text(encoding="utf-8"))
                for dlv in data.get("deliveries", []) if isinstance(data, dict) else []:
                    if isinstance(dlv, dict) and dlv.get("id"):
                        d = deliveries.setdefault(dlv["id"], {"delivery_id": dlv["id"]})
                        if dlv.get("event_id"):
                            d.setdefault("event_id", dlv["event_id"])
                        if dlv.get("endpoint_id"):
                            d.setdefault("endpoint_id", dlv["endpoint_id"])
            except Exception:
                continue

    return {
        "skipped_rows": skipped_rows,
        "counts": {
            "events": len(events),
            "deliveries": len(deliveries),
            "merchant_rows": len(merchant_rows),
            "snapshots": snapshots_count,
        },
        "events": events,
        "deliveries": {
            dlv_id: {
                **info,
                "egress_statuses": sorted(egress_statuses.get(dlv_id, set())),
                "worker_statuses": sorted(worker_statuses.get(dlv_id, set())),
            }
            for dlv_id, info in deliveries.items()
        },
        "merchant_rows": merchant_rows,
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python3 scripts/parse_evidence.py <incident-dir>", file=sys.stderr)
        sys.exit(1)
    summary = parse_incident_dir(Path(sys.argv[1]))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
