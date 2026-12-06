# SchedLens

Was a Linux thread **ready but not scheduled**, or **asleep waiting for a wakeup**? SchedLens reads Perfetto's thread-state intervals and reports time by state, plus the longest individual interval in each state. It is a local, read-only tool; it does not upload inputs.

## Reproduce the demo

Requires Python 3.10+. No packages or accounts are needed for the synthetic fixture.

```sh
python schedlens.py --csv synthetic.csv --utid 7
python -m unittest -v
```

This synthetic thread spent **9 ms runnable**, including one **8 ms** interval; **3 ms running**, **4 ms asleep**, and **2 ms in uninterruptible sleep**. The 9 ms is time eligible for CPU execution but not running, not proof of CPU saturation. A state alone does not identify the blocking resource or the cause of scheduling latency. The final unfinished interval is counted separately and adds no duration.

## Analyze a trace

In Perfetto's SQL workspace, use the following queries to find the trace-local thread ID and export its states as CSV. Replace 7 with your trace's UTID; do not substitute the OS TID.

```sql
SELECT utid, tid, name FROM thread ORDER BY utid;
SELECT utid, ts, dur, state FROM thread_state WHERE utid = 7 ORDER BY ts;
```

Then run `python schedlens.py --csv export.csv --utid 7`. The optional direct-input mode uses `python -m pip install perfetto` and `python schedlens.py --trace recording.pftrace --utid 7`; the Perfetto package may download a Trace Processor executable on first use. To clip intervals to a half-open time window, add `--from-ns` and/or `--to-ns`.

The report sums **observed completed slices**, not the entire wall-clock span. Gaps and negative durations do not contribute; unknown states remain in an explicit Other bucket. See [Perfetto CPU scheduling docs](https://perfetto.dev/docs/data-sources/cpu-scheduling) and the [PerfettoSQL table reference](https://perfetto.dev/docs/analysis/stdlib-docs).

## Demo provenance

The fixture is hand-authored synthetic data, not a device recording. No company code, traces, identifiers or credentials are included. No AI provider is required to run the tool.
