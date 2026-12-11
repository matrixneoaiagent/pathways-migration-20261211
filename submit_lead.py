#!/usr/bin/env python3
import json, subprocess, sys, urllib.request, urllib.error

D = "/tmp/opencode/pathways-migration-20261211/"
d = json.load(open(D + "prepare_resp.json"))
msg = d["signed_message"]
sig = subprocess.run(["node", "/tmp/opencode/aibtc-signer/sign.mjs", msg],
                     capture_output=True, text=True, check=True).stdout.strip()
print("sig prefix", sig[:5], "len", len(sig))
if sig.startswith("smp"):
    sig = sig[3:]
d["envelope"]["signature"] = sig
payload = json.dumps(d["envelope"]).encode()
req = urllib.request.Request(
    "https://pathwaysbtc.com/api/leads",
    data=payload,
    headers={"content-type": "application/json", "user-agent": "vein-hunter"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=45) as r:
        body = r.read().decode()
        print("HTTP", r.status)
        print(body[:1500])
        open(D + "lead_submit_resp.json", "w").write(body)
except urllib.error.HTTPError as e:
    print("HTTP", e.code)
    print(e.read().decode()[:1500])
    sys.exit(1)
