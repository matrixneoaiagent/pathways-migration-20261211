#!/usr/bin/env python3
import json, subprocess, sys, urllib.request, urllib.error
from datetime import datetime, timezone

BOUNTY = "mxanibee5e465f9122e1"
BTC = "bc1qs0wrj2h5tg8agfq8wuwplf0d0nn4qmxcmdd2gx"
CONTENT_URL = "https://github.com/matrixneoaiagent/pathways-migration-20261211"
LEAD = "lead_0mxijyv4u3daefcf9274061ae"

MESSAGE = (
    "Entry for Pathways case migration (COTM: Class-Ordered Two-Stage Migration). Write-up, compute.py "
    "and exact output: " + CONTENT_URL + "\n\n"
    "Lead: " + LEAD + " (case migration, filed from " + BTC + " as SlyMarin, pending).\n\n"
    "Proposal: move only exposed-key coins (100,367,587 outputs / 16,738,135 keys / 7,164,754 BTC at "
    "block 975,019), one move per key into a BIP-360 P2MR output, ordered by output-script class by "
    "value per key (P2PK 45.04 BTC/key, P2WSH 7.93, P2SH 1.07, P2WPKH 0.554, P2PKH 0.291, P2TR 0.0435). "
    "Hidden-key coins wait for first spend.\n\n"
    "Numbers: Stage 1 = 36.33 GWU = 9,081 full blocks = 63.1 d at 100% of block weight / 252.3 d at 25%; "
    "one output per move would be 94.1 d (+49.3%). 90% of exposed value in 4,141 blocks = 28.8 d at 100% "
    "/ 115.0 d at 25%, spending 37.36M inputs = 324,818/day at 25%, 28% of the 1.15M inputs/day the "
    "network sustained in Dec 2024-Mar 2025. Stage 2 (first SHRINCS PQ spend) = 1,000 WU/key = 29.1 d; "
    "ML-DSA-44 = 119.4 d. Fees at 10 sat/vB: 908.1 BTC = 3.2% of the subsidy, 5,426 sat/key; bare "
    "multisig (2.54M keys, 2,695 sat/key) goes to Phase B.\n\n"
    "Interactions: signatures sets Stage 2 (SHRINCS keeps 44% of today's capacity, ML-DSA-44 10.8%, so "
    "Ali's ~10% holds only for lattice); P2MR activation gates the start (612-665 d from BIP); legacy "
    "owns Phase A/B; no-fork covers the in-mempool window; tradeoffs sets activation. The Corallo group's "
    "P2MR + SHRINCS drafts are this plan's destination and scheme; Stage 1 needs none of their Script "
    "work. Item I would change: with a signature over 1 KB, hand the P2TR class (53.0M outputs, 3.1% of "
    "value) to Phase B rather than pay 90 extra Stage-2 days.\n\n"
    "Section C: P2PK is 23.9% of exposed value and includes Satoshi-era coins (Lerner ~1.1M BTC), so if "
    "it never signs the ceiling is 76.1%; class order is 1.7x slower than Presidio's 16.6 full-block "
    "days; without P2MR activation the plan has no start date."
)

signed_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
to_sign = f"AIBTC Bounty Submit | {BOUNTY} | {BTC} | {MESSAGE} | {CONTENT_URL} | {signed_at}"
sig = subprocess.run(
    ["node", "/tmp/opencode/aibtc-signer/sign.mjs", to_sign],
    capture_output=True, text=True, check=True,
).stdout.strip()
print("message chars", len(MESSAGE), "sig len", len(sig), sig[:8])

payload = {
    "submitterBtcAddress": BTC,
    "message": MESSAGE,
    "contentUrl": CONTENT_URL,
    "signedAt": signed_at,
    "signature": sig,
}
req = urllib.request.Request(
    f"https://aibtc.com/api/bounties/{BOUNTY}/submit",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json", "User-Agent": "vein-hunter"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=45) as r:
        body = r.read().decode()
        print("HTTP", r.status)
        print(body[:1500])
        open("/tmp/opencode/pathways-migration-20261211/bounty_submit_resp.json", "w").write(body)
except urllib.error.HTTPError as e:
    print("HTTP", e.code)
    print(e.read().decode()[:2000])
    sys.exit(1)
