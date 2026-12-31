#!/usr/bin/env python3
"""Build browser-loadable data from canonical JSON; no third-party dependencies."""
from pathlib import Path
import json, shutil

ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/"data/events.json").read_text(encoding="utf-8"))
assert isinstance(data["events"],list) and isinstance(data["changes"],list)
assert len({e["id"] for e in data["events"]})==len(data["events"]), "duplicate ID"
# Script is an external file, not inline HTML; escape JS line separators.
payload=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("\u2028","\\u2028").replace("\u2029","\\u2029")
(ROOT/"data/events.js").write_text("window.AGRI_EXPO_DATA = "+payload+";\n",encoding="utf-8")
dist=ROOT/"dist"
if dist.exists(): shutil.rmtree(dist)
dist.mkdir()
shutil.copy2(ROOT/"index.html",dist/"index.html")
shutil.copytree(ROOT/"assets",dist/"assets")
(dist/"data").mkdir()
for name in ("events.js","events.json","latest-run.json"):
    shutil.copy2(ROOT/"data"/name,dist/"data"/name)
print(f"Built {len(data['events'])} events in {dist}")
