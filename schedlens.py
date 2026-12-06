#!/usr/bin/env python3
"""Summarize Perfetto thread states by trace-local utid; never upload traces."""
import argparse
from collections import Counter
import csv
import json
import sys

BUCKETS = ("running", "runnable", "sleeping", "uninterruptible", "other")
QUERY = "SELECT ts,dur,state FROM thread_state WHERE utid = {} ORDER BY ts"

def bucket(state):
    if state == "Running":
        return "running"
    if state in ("R", "R+"):
        return "runnable"
    if state == "S":
        return "sleeping"
    if state and state.startswith("D"):
        return "uninterruptible"
    return "other"

def analyze(rows, start=None, end=None):
    totals = dict.fromkeys(BUCKETS, 0)
    longest = dict.fromkeys(BUCKETS, 0)
    counts = Counter()
    incomplete = 0
    for ts, dur, state in rows:
        if dur < 0:
            if end is None or ts < end:
                incomplete += 1
            continue
        lo = ts if start is None else max(ts, start)
        hi = ts + dur if end is None else min(ts + dur, end)
        if hi <= lo:
            continue
        label = bucket(state)
        span = hi - lo
        totals[label] += span
        longest[label] = max(span, longest[label])
        counts[label] += 1
    return dict(observed_ns=sum(totals.values()), incomplete_rows_not_counted=incomplete,
                states={label: dict(total_ns=totals[label], longest_ns=longest[label],
                                    slices=counts[label]) for label in BUCKETS})

def read_trace(path, utid):
    from perfetto.trace_processor import TraceProcessor
    with TraceProcessor(trace=path) as tp:
        for row in tp.query(QUERY.format(utid)):
            yield int(row.ts), int(row.dur), row.state

def read_csv(path, utid):
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if int(row["utid"]) == utid:
                yield int(row["ts"]), int(row["dur"]), row["state"]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--csv", help="Perfetto export with columns utid,ts,dur,state")
    src.add_argument("--trace", help="Local trace; requires the optional perfetto package")
    parser.add_argument("--utid", required=True, type=int)
    parser.add_argument("--from-ns", type=int)
    parser.add_argument("--to-ns", type=int)
    args = parser.parse_args()
    if (args.from_ns is not None and args.to_ns is not None
            and args.from_ns >= args.to_ns):
        parser.error("--from-ns must be less than --to-ns")
    try:
        rows = (read_csv(args.csv, args.utid) if args.csv else
                read_trace(args.trace, args.utid))
        result = analyze(rows, args.from_ns, args.to_ns)
    except (ImportError, OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Cannot read input: {exc}\n")
    if not result["observed_ns"]:
        print("No completed positive-duration slices in this selection.", file=sys.stderr)
    print(json.dumps({"utid": args.utid, **result}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
