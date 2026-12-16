import csv
import io
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.redaction import redact_sensitive_text

TIMESTAMP_PATTERNS = [
    re.compile(r"(\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)"),
    re.compile(r"(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})"),
    re.compile(r"([A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2})"),
]

SEVERITY_REGEX = re.compile(
    r"\b(CRITICAL|FATAL|EMERGENCY|ALERT|ERROR|ERR|SEVERE|WARNING|WARN|INFO|NOTICE|DEBUG|TRACE)\b",
    re.IGNORECASE,
)

STACK_TRACE_START = re.compile(
    r"(Traceback \(most recent call last\):|^[A-Za-z0-9_.]*(?:Exception|Error|Throwable)\s*:)",
    re.IGNORECASE,
)
STACK_FRAME_LINE = re.compile(
    r"^\s*(at\s+|File\s+\"|Caused by:|Traceback|\.\.\.\s+\d+\s+more|[\w.$]+Error:|[\w.$]+Exception:)"
)

UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
HEX_RE = re.compile(r"\b0x[0-9a-fA-F]+\b")
NUM_RE = re.compile(r"\b\d{3,}\b")
TS_INLINE_RE = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?")


def normalize_severity(raw: Optional[str]) -> str:
    if not raw:
        return "INFO"
    val = raw.upper().strip()
    if val in ("CRITICAL", "FATAL", "EMERGENCY", "ALERT"):
        return "CRITICAL"
    if val in ("ERROR", "ERR", "SEVERE"):
        return "ERROR"
    if val in ("WARNING", "WARN"):
        return "WARNING"
    if val in ("DEBUG", "TRACE"):
        return "DEBUG"
    return "INFO"


def parse_timestamp(raw: str) -> Optional[datetime]:
    if not raw:
        return None
    cleaned = raw.strip().replace("Z", "+00:00").replace("/", "-")
    for fmt in (
        "%Y-%m-%dT%H:%M:%S.%f%z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%d %H:%M:%S.%f%z",
        "%Y-%m-%d %H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
    ):
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        dt = datetime.strptime(f"{datetime.now(timezone.utc).year} {cleaned}", "%Y %b %d %H:%M:%S")
        return dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def normalize_error_signature(message: str) -> str:
    sig = TS_INLINE_RE.sub("<TS>", message)
    sig = UUID_RE.sub("<UUID>", sig)
    sig = HEX_RE.sub("<HEX>", sig)
    sig = NUM_RE.sub("<NUM>", sig)
    sig = re.sub(r"\s+", " ", sig).strip()
    return sig[:180]


def _parse_csv_events(content: str) -> List[Dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        return []
    events: List[Dict[str, Any]] = []
    lower_map = {name.lower().strip(): name for name in reader.fieldnames}
    ts_col = next((lower_map[k] for k in ("timestamp", "time", "datetime", "date", "created_at") if k in lower_map), None)
    sev_col = next((lower_map[k] for k in ("level", "severity", "log_level", "status") if k in lower_map), None)
    msg_col = next((lower_map[k] for k in ("message", "msg", "error", "details", "log", "description") if k in lower_map), None)

    for idx, row in enumerate(reader, start=2):
        raw_ts = str(row.get(ts_col, "")).strip() if ts_col else ""
        raw_sev = str(row.get(sev_col, "")).strip() if sev_col else ""
        raw_msg = str(row.get(msg_col, "")).strip() if msg_col else " | ".join(
            f"{k}={v}" for k, v in row.items() if v
        )
        if not raw_sev:
            m = SEVERITY_REGEX.search(raw_msg)
            raw_sev = m.group(1) if m else "INFO"
        dt = parse_timestamp(raw_ts) if raw_ts else None
        events.append(
            {
                "line_number": idx,
                "timestamp": dt,
                "timestamp_raw": raw_ts or None,
                "severity": normalize_severity(raw_sev),
                "message": raw_msg,
            }
        )
    return events


def _parse_text_events(content: str) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    lines = content.splitlines()
    events: List[Dict[str, Any]] = []
    stack_traces: List[Dict[str, Any]] = []

    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue

        # Detect multi-line stack traces
        if STACK_TRACE_START.search(line):
            start_line = i + 1
            block = [line]
            j = i + 1
            while j < len(lines) and (STACK_FRAME_LINE.match(lines[j]) or lines[j].startswith("    ") or lines[j].startswith("\t")):
                block.append(lines[j])
                j += 1
                if len(block) >= 25:
                    break
            if len(block) >= 2:
                exc_line = block[-1].strip() if "Traceback" in block[0] else block[0].strip()
                exc_type = exc_line.split(":")[0][:80] if ":" in exc_line else "RuntimeException"
                excerpt_redacted, _ = redact_sensitive_text("\n".join(block[:12]))
                stack_traces.append(
                    {
                        "exception_type": exc_type,
                        "line_start": start_line,
                        "frame_count": max(1, len(block) - 1),
                        "excerpt": excerpt_redacted[:1200],
                    }
                )
                events.append(
                    {
                        "line_number": start_line,
                        "timestamp": None,
                        "timestamp_raw": None,
                        "severity": "ERROR",
                        "message": exc_line[:500],
                    }
                )
                i = j
                continue

        ts_raw = None
        dt = None
        for pat in TIMESTAMP_PATTERNS:
            m = pat.search(line)
            if m:
                ts_raw = m.group(1)
                dt = parse_timestamp(ts_raw)
                break

        sev_match = SEVERITY_REGEX.search(line)
        sev = normalize_severity(sev_match.group(1) if sev_match else None)
        if sev == "INFO" and any(k in line.lower() for k in ("exception", "traceback", "failed", "segfault", "outofmemory")):
            sev = "ERROR"

        events.append(
            {
                "line_number": i + 1,
                "timestamp": dt,
                "timestamp_raw": ts_raw,
                "severity": sev,
                "message": line.strip()[:1000],
            }
        )
        i += 1

    return events, stack_traces


def parse_log_content(content: str, file_format: str) -> Dict[str, Any]:
    """Deterministic log parser for .log, .txt, and .csv files with secret redaction."""
    redacted_content, redaction_counts = redact_sensitive_text(content)
    total_lines = len(redacted_content.splitlines())

    stack_traces: List[Dict[str, Any]] = []
    if file_format.lower() == ".csv":
        events = _parse_csv_events(redacted_content)
    else:
        events, stack_traces = _parse_text_events(redacted_content)

    severity_counts: Dict[str, int] = {
        "CRITICAL": 0,
        "ERROR": 0,
        "WARNING": 0,
        "INFO": 0,
        "DEBUG": 0,
    }
    error_groups_map: Dict[str, Dict[str, Any]] = {}
    timestamps: List[datetime] = []

    for ev in events:
        sev = ev["severity"]
        severity_counts[sev] = severity_counts.get(sev, 0) + 1
        if ev["timestamp"] is not None:
            timestamps.append(ev["timestamp"])

        if sev in ("CRITICAL", "ERROR", "WARNING"):
            sig = normalize_error_signature(ev["message"])
            ts_str = ev["timestamp"].isoformat() if ev["timestamp"] else ev.get("timestamp_raw")
            if sig not in error_groups_map:
                error_groups_map[sig] = {
                    "signature": sig,
                    "severity": sev,
                    "count": 1,
                    "first_seen": ts_str,
                    "last_seen": ts_str,
                    "sample_message": ev["message"][:400],
                }
            else:
                grp = error_groups_map[sig]
                grp["count"] += 1
                if ts_str:
                    grp["last_seen"] = ts_str
                if sev == "CRITICAL":
                    grp["severity"] = "CRITICAL"

    sorted_groups = sorted(
        error_groups_map.values(),
        key=lambda g: (1 if g["severity"] == "CRITICAL" else 0, g["count"]),
        reverse=True,
    )
    repeated_errors = [g for g in sorted_groups if g["count"] >= 2][:20]

    # Build timeline buckets (minute buckets if timestamps present, else 20-line windows)
    timeline_buckets: List[Dict[str, Any]] = []
    if len(timestamps) >= max(3, int(len(events) * 0.4)):
        buckets: Dict[str, Dict[str, Any]] = defaultdict(
            lambda: {
                "window": "",
                "total": 0,
                "CRITICAL": 0,
                "ERROR": 0,
                "WARNING": 0,
                "INFO": 0,
                "DEBUG": 0,
                "signatures": Counter(),
            }
        )
        for ev in events:
            dt = ev["timestamp"]
            key = dt.strftime("%Y-%m-%d %H:%M") if dt else "unassigned"
            b = buckets[key]
            b["window"] = key
            b["total"] += 1
            b[ev["severity"]] += 1
            if ev["severity"] in ("CRITICAL", "ERROR"):
                b["signatures"][normalize_error_signature(ev["message"])] += 1

        for key in sorted(buckets.keys()):
            if key == "unassigned":
                continue
            b = buckets[key]
            timeline_buckets.append(
                {
                    "window": b["window"],
                    "total": b["total"],
                    "critical": b["CRITICAL"],
                    "error": b["ERROR"],
                    "warning": b["WARNING"],
                    "info": b["INFO"],
                    "debug": b["DEBUG"],
                    "unique_error_sigs": len(b["signatures"]),
                }
            )
    else:
        chunk_size = max(5, min(25, max(1, len(events) // 8)))
        for idx in range(0, len(events), chunk_size):
            chunk = events[idx : idx + chunk_size]
            sev_c = Counter(e["severity"] for e in chunk)
            sigs = Counter(
                normalize_error_signature(e["message"])
                for e in chunk
                if e["severity"] in ("CRITICAL", "ERROR")
            )
            timeline_buckets.append(
                {
                    "window": f"Lines {chunk[0]['line_number']}-{chunk[-1]['line_number']}",
                    "total": len(chunk),
                    "critical": sev_c["CRITICAL"],
                    "error": sev_c["ERROR"],
                    "warning": sev_c["WARNING"],
                    "info": sev_c["INFO"],
                    "debug": sev_c["DEBUG"],
                    "unique_error_sigs": len(sigs),
                }
            )

    timestamps.sort()
    return {
        "total_lines": total_lines,
        "parsed_events": len(events),
        "severity_counts": severity_counts,
        "time_range_start": timestamps[0].isoformat() if timestamps else None,
        "time_range_end": timestamps[-1].isoformat() if timestamps else None,
        "error_groups": sorted_groups[:30],
        "repeated_errors": repeated_errors,
        "stack_traces": stack_traces[:20],
        "timeline_buckets": timeline_buckets,
        "redactions_applied": redaction_counts,
    }
