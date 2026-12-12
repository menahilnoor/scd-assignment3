# SCD Assignment 3 – Spikes and Load Tests (Q3 and Q4)

Software Construction and Development (CSE325)
Menahil Noor – SP24-BSE-035

AI tool used for code generation: Claude (Anthropic), model Claude Opus 5.5.

## Folder structure

```
q3_libseat_bookings/
    main.py          FastAPI spike: /v1/bookings (confirm inside request) and /v2/bookings (confirm on a queue)
    locustfile.py    Locust test, variant chosen with VARIANT=v1 or VARIANT=v2
    results/         Locust CSV, HTML reports and screenshots for every run
q4_campuseats_status/
    main.py          FastAPI spike (under 60 lines): /status (polling) and /stream (server-sent events)
    locustfile.py    Locust test, variant chosen with VARIANT=poll or VARIANT=sse
    results/         Locust CSV, HTML reports and screenshots for every run
requirements.txt
```

## Setup

Python 3.10 or newer.

```
pip install -r requirements.txt
```

## Q3 – LibSeat booking endpoint

Start the server (terminal 1):

```
cd q3_libseat_bookings
uvicorn main:app --port 8000
```

Quick manual check (terminal 2):

```
curl -X POST localhost:8000/v1/bookings -H "content-type: application/json" -d "{\"student_id\": \"S1\", \"seat_id\": 1}"
curl -X POST localhost:8000/v2/bookings -H "content-type: application/json" -d "{\"student_id\": \"S2\", \"seat_id\": 2}"
curl localhost:8000/stats
```

Load test (terminal 2). Only one variable changes per run: the number of users (100 or 200) or the variant.
Restart the server before each run so every run starts with empty data.

Linux / macOS:
```
VARIANT=v1 locust -f locustfile.py --headless -u 100 -r 10 -t 60s --host http://localhost:8000 --html results/v1_100users.html
```

Windows PowerShell:
```
$env:VARIANT="v1"; locust -f locustfile.py --headless -u 100 -r 10 -t 60s --host http://localhost:8000 --html results/v1_100users.html
```

Repeat with `-u 200` and with `VARIANT=v2`. To use the Locust web UI instead, run `locust -f locustfile.py --host http://localhost:8000` and open http://localhost:8089.

## Q4 – CampusEats order status

Start the server (terminal 1):

```
cd q4_campuseats_status
uvicorn main:app --port 8001
```

Quick manual check (terminal 2):

```
curl localhost:8001/status/5
curl -N localhost:8001/stream/5
```

Load test (terminal 2), at 50, 100 and 200 users for each variant:

```
VARIANT=poll locust -f locustfile.py --headless -u 50 -r 10 -t 60s --host http://localhost:8001 --html results/poll_50users.html
VARIANT=sse  locust -f locustfile.py --headless -u 50 -r 10 -t 60s --host http://localhost:8001 --html results/sse_50users.html
```

The locustfile reports a custom row called **STALENESS**: the time between a status changing on the server
and the student's phone seeing it. Its 95th percentile is compared with the 3-second scenario.

## Results summary

All runs: spawn rate 10 users/s, 60 s per run, server and Locust on the same 2-core machine.

Q3 (target p95 ≤ 1 s):

| Variant | Users | p95 (ms) | Meets 1 s? |
|---|---|---|---|
| v1 inline | 100 | 310 | Yes |
| v1 inline | 200 | 310 | Yes |
| v2 queued | 100 | 7 | Yes |
| v2 queued | 200 | 7 | Yes |
| v1 inline (extra) | 400 | 1100 | No |
| v2 queued (extra) | 400 | 12 | Yes |

Q4 (target: status visible within 3 s):

| Variant | Users | p95 staleness (ms) | Meets 3 s? |
|---|---|---|---|
| Polling | 50 / 100 / 200 | 1900 / 1900 / 1900 | Yes |
| SSE | 50 / 100 / 200 | 100 / 93 / 100 | Yes |
