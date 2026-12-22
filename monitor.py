"""Dependency-free Linux system dashboard. Run: python3 monitor.py."""
import argparse
import json
import os
import shutil
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def snapshot():
    mem = {}
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for line in f:
                name, value = line.split(":", 1)
                mem[name] = int(value.split()[0])
    except OSError:
        pass
    total = mem.get("MemTotal")
    available = mem.get("MemAvailable")
    disk = shutil.disk_usage("/")
    return {
        "timestamp": int(time.time()),
        "load_1m": round(os.getloadavg()[0], 2) if hasattr(os, "getloadavg") else None,
        "cpu_cores": os.cpu_count(),
        "memory_used_pct": round(100 * (total-available)/total, 1) if total and available is not None else None,
        "disk_used_pct": round(100 * disk.used/disk.total, 1),
    }

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Live System Monitor</title><style>
*{box-sizing:border-box}body{margin:0;background:#0b1220;color:#e2e8f0;font:16px system-ui}main{max-width:920px;margin:auto;padding:36px 20px}
h1{font-size:32px;margin:0}p{color:#94a3b8}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px}.card{border:1px solid #334155;background:#111d30;border-radius:12px;padding:20px}.label{font-size:14px;color:#a5b4c7}.value{font-size:32px;font-weight:700;margin:8px 0}.track{height:7px;background:#25354a;border-radius:6px;overflow:hidden}.bar{height:100%;background:#38bdf8;width:0;transition:width .3s}#status{color:#38bdf8;font-size:14px}footer{color:#94a3b8;margin-top:24px;font-size:14px}</style>
<main><h1>Live System Monitor</h1><p>Host telemetry streamed every two seconds.</p><p id="status" role="status">Connecting...</p>
<section class="grid">
<div class="card"><div class="label">1-minute load average</div><div class="value" id="load">—</div><div id="cores" class="label"></div></div>
<div class="card"><div class="label">Memory used</div><div class="value" id="mem">—</div><div class="track"><div id="mbar" class="bar"></div></div></div>
<div class="card"><div class="label">Root disk used</div><div class="value" id="disk">—</div><div class="track"><div id="dbar" class="bar"></div></div></div>
</section><footer id="updated">Waiting for measurements.</footer></main>
<script>
const el=id=>document.getElementById(id);
const stream=new EventSource('/events');
const pct=(value)=>value===null?'N/A':value+'%';
stream.onmessage=e=>{const d=JSON.parse(e.data);el('status').textContent='Live · connected';el('load').textContent=d.load_1m??'N/A';el('cores').textContent=d.cpu_cores+' logical cores';el('mem').textContent=pct(d.memory_used_pct);el('disk').textContent=pct(d.disk_used_pct);el('mbar').style.width=(d.memory_used_pct??0)+'%';el('dbar').style.width=d.disk_used_pct+'%';el('updated').textContent='Updated '+new Date(d.timestamp*1000).toLocaleTimeString()};
stream.onerror=()=>el('status').textContent='Disconnected · reconnecting';
</script></html>"""

class Handler(BaseHTTPRequestHandler):
    def reply(self, body, content_type, status=200):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        route = self.path.split("?", 1)[0]
        if route == "/":
            self.reply(PAGE, "text/html; charset=utf-8")
        elif route == "/health":
            self.reply('{"status":"ok"}', "application/json")
        elif route == "/metrics":
            self.reply(json.dumps(snapshot()), "application/json")
        elif route == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            try:
                while True:
                    self.wfile.write(("data: " + json.dumps(snapshot()) + "\n\n").encode())
                    self.wfile.flush()
                    time.sleep(2)
            except (BrokenPipeError, ConnectionResetError):
                pass
        else:
            self.reply('{"error":"not found"}', "application/json", 404)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Dashboard: http://{args.host}:{server.server_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
