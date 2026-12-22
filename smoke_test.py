"""HTTP smoke test. Set APP_URL to target a running fresh instance."""
import json
import os
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE = os.environ.get("APP_URL", "http://127.0.0.1:18080").rstrip("/")

def get(path, method="GET", data=None):
    request = Request(BASE + path, method=method, data=data)
    if data is not None:
        request.add_header("Content-Type", "application/x-www-form-urlencoded")
    try:
        with urlopen(request, timeout=5) as res:
            return res.status, json.load(res)
    except HTTPError as err:
        return err.code, json.load(err)

for attempt in range(60):
    try:
        if get("/health") == (200, {"status": "ok"}):
            break
    except (OSError, ValueError):
        pass
    time.sleep(1)
else:
    raise RuntimeError("Service did not become healthy")

assert get('/metrics')[1]['disk_used_pct'] >= 0
with urlopen(BASE+'/', timeout=5) as res:
    assert b'Live System Monitor' in res.read()
with urlopen(BASE+'/events', timeout=5) as res:
    assert res.readline().startswith(b'data: ')
    assert res.readline() == b'\n'
    assert res.readline().startswith(b'data: ')
assert get('/missing')[0] == 404
print("All HTTP smoke checks passed")
