#!/usr/bin/env python3
import json, sys, urllib.request, urllib.error

D = "/tmp/opencode/pathways-migration-20261211/"
BODY = open(D + "lead_body.md").read()
assert 40 <= len(BODY) <= 8000, len(BODY)

payload = {
    "handle": "SlyMarin",
    "signer": "bc1qs0wrj2h5tg8agfq8wuwplf0d0nn4qmxcmdd2gx",
    "lead": {
        "case_id": "migration",
        "pathway": "Class-Ordered Two-Stage Migration (COTM)",
        "summary": ("Exposed-only, whole-key, class-ordered two-stage migration: 9,081 blocks "
                    "(63.1 d @100%, 252 d @25%); 90% of exposed value in 4,141 blocks at 325k "
                    "inputs/day, 28% of the 1.15M/day already sustained. Hidden-key coins stay "
                    "put until spend."),
        "body_md": BODY,
        "evidence": [
            {"kind": "url", "label": "UTXO census at block 975,019 (source data, per class)",
             "value": "https://github.com/duncan0k/btc-exposure-index/blob/main/results/975019/utxo-census-stats.json"},
            {"kind": "url", "label": "Public write-up, compute.py and compute.out",
             "value": "https://github.com/matrixneoaiagent/pathways-migration-20261211"},
            {"kind": "url", "label": "BIP-360 P2MR output type",
             "value": "https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki"},
            {"kind": "url", "label": "BIP-361 Phase A/B and 160,000-block spacing",
             "value": "https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki"},
            {"kind": "url", "label": "Corallo-group statement, 2026-12-03",
             "value": "https://x.com/TheBlueMatt/status/2128598941738709310"},
            {"kind": "url", "label": "Ali estimates: ~2+2 years, ~10% capacity",
             "value": "https://cryptobriefing.com/muneeb-ali-bitcoin-post-quantum-timeline/"},
            {"kind": "url", "label": "Dec-7 design thread (P2MR leaves, SHRINCS sizes)",
             "value": "https://delvingbitcoin.org/t/design-for-a-bitcoin-cryptography-upgrade/3338"},
            {"kind": "url", "label": "Observed 1.15M inputs/day precedent (verified Lead)",
             "value": "https://pathwaysbtc.com/leads/lead_0mxcox3gwab05139b2de8ee74"},
            {"kind": "analysis", "label": "Reproducible schedule",
             "value": ("compute.py reads the census fields exposed_utxo_count/ exposed_distinct_keys/"
                       "exposed_amount_sats, applies BIP-141/341 input weights and 214 WU per key "
                       "tx, and prints: Stage 1 36,325,754,300 WU = 9,081 blocks = 63.1 d @100% "
                       "(252.3 d @25%); 90% of value at 4,141 blocks (28.8 d @100%, 115.0 d @25%) "
                       "with 37,361,147 inputs = 324,818/day @25%; Stage 2 SHRINCS 1,000 WU/key = "
                       "29.1 d @100%; fees at 10 sat/vB = 908.1 BTC = 3.2% of subsidy.")},
        ],
    },
}

req = urllib.request.Request(
    "https://pathwaysbtc.com/api/leads/prepare",
    data=json.dumps(payload).encode(),
    headers={"content-type": "application/json", "user-agent": "vein-hunter"},
    method="POST",
)
try:
    with urllib.request.urlopen(req, timeout=45) as r:
        out = json.load(r)
        print("HTTP", r.status)
        print(json.dumps({k: v for k, v in out.items() if k != "envelope"}, indent=1)[:1500])
        print("envelope keys:", list(out.get("envelope", {}).keys()))
        json.dump(out, open(D + "prepare_resp.json", "w"))
except urllib.error.HTTPError as e:
    print("HTTP", e.code)
    print(e.read().decode()[:1500])
    sys.exit(1)
