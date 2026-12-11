#!/usr/bin/env python3
"""
Class-Ordered Two-Stage Migration (COTM) -- reproducible arithmetic.

Input: results/975019/utxo-census-stats.json from
  https://github.com/duncan0k/btc-exposure-index
  (UTXO set at block 975,019, obtained with Bitcoin Core dumptxoutset)

Everything below is derived from four published fields per class:
utxo_count, distinct_keys, exposed_utxo_count, exposed_amount_sats.

No address clustering, no external datasets, no estimates except the input
weights, which are BIP-141/BIP-341 base sizes (the same table Presidio and the
Pathways migration Leads use) and are printed so a reader can swap them.
"""
import json
import sys

CENSUS = "utxo-census-stats-975019.json"
MAX_WEIGHT = 4_000_000          # consensus block weight limit
BLOCKS_PER_DAY = 144
P2MR_OUTPUT_WU = 172            # 43 B * 4 (leading Pathways figures; BIP-360 OP_2 <32 B>)
TX_OVERHEAD_WU = 40             # version 4 + locktime 4 + 2 varints = 10 B
SEGWIT_MARKER_WU = 2
FEE_RATES = [1, 5, 10, 25, 50, 100]   # sat/vB

# input weight units, one input of each class (BIP-141/341 base sizes)
INPUT_WU = {
    "p2pk": 460,      # 65 B scriptSig + 36+4 outpoint/sequence
    "p2wsh": 420,     # 41 B base + 104 B witness approx (2-of-3-ish); see note
    "p2sh": 560,      # 139 B scriptSig approx
    "p2wpkh": 272,    # 41 B base + 107 B witness (72 B sig + 33 B key)
    "p2pkh": 592,     # 148 B scriptSig
    "p2tr": 230,      # key-path: 41 B base + 66 B witness
    "bare_multisig": 460,
}

# Stage 2: first PQ spend of a P2MR output, SHRINCS stateful
# witness = 1 (items) + 548 B sig + 48 B pubkey + 34 B control block - overlap:
# the design thread's figure is 622 B witness for a depth-1 P2MR hash-based leaf.
PQ_WITNESS_B = 622
PQ_INPUT_WU = (36 + 4 + 1) * 4 + PQ_WITNESS_B     # 164 + 622 = 786 WU = 196.5 vB

# ML-DSA-44 alternative: 2,420 B sig + 1,312 B pubkey in the witness
MLDSA_WITNESS_B = 2_420 + 1_312
MLDSA_INPUT_WU = (36 + 4 + 1) * 4 + MLDSA_WITNESS_B


def sats(x):
    return x / 1e8


def main():
    d = json.load(open(CENSUS))
    cl = d["classes"]
    total_exposed_sats = d["totals"]["exposed_amount_sats"]
    total_exposed_utxos = d["totals"]["exposed_utxo_count"]
    total_exposed_keys = d["totals"]["exposed_distinct_keys"]

    print("=== census (block 975,019) ===")
    print(f"UTXO set: {d['snapshot']['coins_count']:,} outputs, "
          f"{sats(d['totals']['amount_sats']):,.2f} BTC")
    print(f"exposed: {total_exposed_utxos:,} outputs / {total_exposed_keys:,} keys / "
          f"{sats(total_exposed_sats):,.2f} BTC "
          f"({100*sats(total_exposed_sats)/sats(d['totals']['amount_sats']):.2f}% of the set)")

    rows = []
    for name, v in cl.items():
        if name == "other" or v.get("exposed_utxo_count", 0) == 0:
            continue
        u = v["exposed_utxo_count"]
        k = v["exposed_distinct_keys"]
        a = v["exposed_amount_sats"]
        iw = INPUT_WU.get(name)
        if iw is None:
            continue
        # whole-key consolidation: every UTXO of the key is an input, one P2MR output
        stage1 = u * iw + k * (TX_OVERHEAD_WU + SEGWIT_MARKER_WU + P2MR_OUTPUT_WU)
        stage2 = k * (PQ_INPUT_WU + TX_OVERHEAD_WU + SEGWIT_MARKER_WU + P2MR_OUTPUT_WU)
        rows.append(dict(cls=name, utxos=u, keys=k, btc=sats(a), iw=iw,
                         stage1_wu=stage1, stage2_wu=stage2,
                         vbytes_per_output=stage1 / u / 4,
                         btc_per_key=sats(a) / k,
                         utxos_per_key=u / k))

    rows.sort(key=lambda r: -r["btc_per_key"])

    print("\n=== class order: value per key (the public ordering signal) ===")
    print(f"{'class':<14}{'outputs':>13}{'keys':>12}{'BTC':>14}{'BTC/key':>10}"
          f"{'in/out':>8}{'WU/key':>10}{'vB/out':>8}")
    for r in rows:
        print(f"{r['cls']:<14}{r['utxos']:>13,}{r['keys']:>12,}{r['btc']:>14,.0f}"
              f"{r['btc_per_key']:>10.4f}{r['utxos_per_key']:>8.2f}"
              f"{r['stage1_wu']/r['keys']:>10,.0f}{r['vbytes_per_output']:>8.1f}")

    s1 = sum(r["stage1_wu"] for r in rows)
    s2 = sum(r["stage2_wu"] for r in rows)
    bt = sum(r["btc"] for r in rows)

    print("\n=== totals (whole-key consolidation, all exposed classes) ===")
    print(f"Stage 1 weight: {s1:,} WU = {s1/4:,} vB = {s1/MAX_WEIGHT:,.0f} full blocks")
    print(f"  {s1/MAX_WEIGHT/BLOCKS_PER_DAY:,.1f} days at 100% of block space")
    print(f"  {s1/MAX_WEIGHT/BLOCKS_PER_DAY*4:,.1f} days at 25%")
    print(f"Stage 2 weight (SHRINCS stateful): {s2:,} WU = "
          f"{s2/MAX_WEIGHT:,.0f} blocks = {s2/MAX_WEIGHT/BLOCKS_PER_DAY:,.1f} d @100%")
    print(f"Stage 2 with ML-DSA-44 witness ({MLDSA_WITNESS_B} B): "
          f"{total_exposed_keys*(MLDSA_INPUT_WU+TX_OVERHEAD_WU+SEGWIT_MARKER_WU+P2MR_OUTPUT_WU)/MAX_WEIGHT/BLOCKS_PER_DAY:,.1f} d @100%")
    print(f"both stages, SHRINCS: {(s1+s2)/MAX_WEIGHT/BLOCKS_PER_DAY:,.1f} d @100%, "
          f"{(s1+s2)/MAX_WEIGHT/BLOCKS_PER_DAY*4:,.1f} d @25%")

    print("\n=== cumulative schedule (class order) ===")
    print(f"{'through':<14}{'cum BTC':>13}{'% exposed':>11}{'cum blocks':>12}"
          f"{'d@100':>8}{'d@25':>8}")
    cw = 0.0
    cb = 0.0
    for r in rows:
        cw += r["btc"]
        cb += r["stage1_wu"] / MAX_WEIGHT
        print(f"{r['cls']:<14}{cw:>13,.0f}{100*cw/bt:>10.1f}%{cb:>12,.0f}"
              f"{cb/BLOCKS_PER_DAY:>8.1f}{cb/BLOCKS_PER_DAY*4:>8.1f}")

    # interpolate the 90%-of-exposed-value point inside the class where it falls
    target = 0.90 * bt
    cw = 0.0
    blocks = 0.0
    for i, r in enumerate(rows):
        if cw + r["btc"] >= target:
            frac = (target - cw) / r["btc"]
            blocks += frac * r["stage1_wu"] / MAX_WEIGHT
            print(f"\n90% of exposed value is reached inside {r['cls']} "
                  f"({100*frac:.1f}% through the class) at {blocks:,.0f} blocks "
                  f"= {blocks/BLOCKS_PER_DAY:.1f} d @100% / {blocks/BLOCKS_PER_DAY*4:.1f} d @25%")
            utxos = sum(x["utxos"] for x in rows[:i]) + frac * r["utxos"]
            print(f"inputs that must be spent to get there: {utxos:,.0f} "
                  f"({utxos/(blocks/BLOCKS_PER_DAY):,.0f}/day at 100%, "
                  f"{utxos/(blocks/BLOCKS_PER_DAY*4):,.0f}/day at 25%)")
            break
        cw += r["btc"]
        blocks += r["stage1_wu"] / MAX_WEIGHT

    print("\n=== fee impact (Stage 1, whole-key consolidation) ===")
    vbytes = s1 / 4
    blocks_100 = s1 / MAX_WEIGHT
    days_100 = blocks_100 / BLOCKS_PER_DAY
    subsidy = 3.125
    miner_rev = days_100 * BLOCKS_PER_DAY * subsidy
    for f in FEE_RATES:
        btc = vbytes * f / 1e8
        print(f"  {f:>3} sat/vB -> {btc:>9,.1f} BTC "
              f"({100*btc/miner_rev:>6.2f}% of {miner_rev:,.0f} BTC subsidy over "
              f"{days_100:.1f} d)")
    print("\n  per-key Stage-1 fee at 10 sat/vB: "
          f"{vbytes*10/total_exposed_keys:,.0f} sat "
          f"({vbytes*10/total_exposed_keys/1e8:.6f} BTC)")
    bm = cl['bare_multisig']
    print("  bare-multisig class: mean "
          f"{bm['exposed_amount_sats']/bm['exposed_distinct_keys']:,.0f} sat/key"
          " -- below the mean fee, the only class the plan abandons to Phase B")

    print("\n=== activity check against the observed Dec 2024-Mar 2025 precedent ===")
    # verified Pathways Lead: 1.15M inputs/day sustained for 90 days
    print(f"  Stage 1 at 100% needs {total_exposed_utxos/days_100:,.0f} inputs/day "
          f"= {100*(total_exposed_utxos/days_100)/1_150_000:.0f}% of 1.15M/day")
    print(f"  Stage 1 at 25% needs {total_exposed_utxos/(days_100*4):,.0f} inputs/day "
          f"= {100*(total_exposed_utxos/(days_100*4))/1_150_000:.0f}% of the "
          "1.15M inputs/day the network actually sustained (blocks 875,659-888,690)")

    print("\n=== one-output-per-key alternative (no consolidation) ===")
    unbatched = sum(r["utxos"] * r["iw"] + r["utxos"] * (TX_OVERHEAD_WU + SEGWIT_MARKER_WU + P2MR_OUTPUT_WU)
                    for r in rows)
    print(f"  Stage 1: {unbatched/MAX_WEIGHT:,.0f} blocks = "
          f"{unbatched/MAX_WEIGHT/BLOCKS_PER_DAY:,.1f} d @100% "
          f"(+{100*(unbatched-s1)/s1:.1f}% vs consolidation)")
    print(f"  Stage 2: {total_exposed_utxos*(PQ_INPUT_WU+TX_OVERHEAD_WU+SEGWIT_MARKER_WU+P2MR_OUTPUT_WU)/MAX_WEIGHT/BLOCKS_PER_DAY:,.1f} d @100%")


if __name__ == "__main__":
    main()
