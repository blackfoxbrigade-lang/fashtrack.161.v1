"""Measure recorded collection coverage. Does not attest deployment or article freshness."""
import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path


def utc(t):
    return datetime.fromtimestamp(t, UTC).isoformat()


def audit(history, now, hours=24):
    if hours < 1 or hours > 8760:
        raise ValueError("choose 1 to 8760 hours")
    end = int(now) // 3600 * 3600
    start = end - hours * 3600
    stamps = sorted({int(row["t"]) for row in history if int(row["t"]) <= now})
    window = [t for t in stamps if start <= t < end]
    buckets = {t // 3600 for t in window}
    first = stamps[0] if stamps else now
    absent = [t for t in range(start, end, 3600) if t // 3600 not in buckets]
    return {"from_utc": utc(start), "until_exclusive_utc": utc(end),
            "observed_hours": len(buckets), "requested_hours": hours,
            "missing_hours_utc": [utc(t) for t in absent if t >= first],
            "unknown_before_history_hours": sum(t < first for t in absent),
            "longest_between_runs_seconds": max((b - a for a, b in zip(stamps, stamps[1:], strict=False) if a < end and b > start), default=None),
            "last_recorded_run_utc": utc(stamps[-1]) if stamps else None,
            "age_seconds": int(now - stamps[-1]) if stamps else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path, help="state/run_history.json")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--now", type=int, help="UTC epoch seconds for reproducible audits")
    args = parser.parse_args()
    print(json.dumps(audit(json.loads(args.history.read_text(encoding="utf-8")),
                           time.time() if args.now is None else args.now, args.hours), indent=2))
