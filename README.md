# Live System Monitor

A real-time Linux host telemetry dashboard built with Python's standard library. Server-Sent Events (SSE) stream fresh measurements to a responsive browser UI every two seconds.

## Features
- Live 1-minute system load, memory utilization and root disk usage
- JSON metrics and health endpoints
- Automatic browser reconnection when the stream drops
- No external Python dependencies

## Run locally
Requires Python 3.10+ and a Linux host for memory metrics.

```sh
python3 monitor.py --port 8080
```

Open http://127.0.0.1:8080 in your browser.

| Endpoint | Purpose |
| --- | --- |
| GET / | Live dashboard |
| GET /metrics | Current metrics (JSON) |
| GET /events | Streaming SSE measurements |
| GET /health | Health check |

## Architecture

Linux /proc and Python OS APIs → HTTP server → SSE → browser dashboard

Routing and data collection run in a threaded HTTP server. The dashboard updates in place, without polling or page reloads.

## Smoke test

```sh
curl http://127.0.0.1:8080/health
curl http://127.0.0.1:8080/metrics
curl -N http://127.0.0.1:8080/events
```

Verified locally: health endpoint, JSON metrics, HTML dashboard, two consecutive streamed events and 404 response.

## Scope

A working portfolio prototype, not production monitoring infrastructure. It binds to localhost by default; authentication, TLS, rate limits, historical storage and alerting are future improvements. Memory metrics depend on Linux /proc; container runtimes may report host rather than container limits.
