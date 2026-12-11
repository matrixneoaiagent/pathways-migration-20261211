### Claim

Migration capacity is not the binding constraint, and the plan should stop measuring it as if it were. Three decisions cut the job by more than half and make it schedulable: (1) move only coins whose keys are already public; (2) move per key, consolidating all of a key's exposed outputs into one BIP-360 P2MR output; (3) order the work by output-script class, a signal anyone can compute from the UTXO set without clustering addresses. On the block 975,019 census that is 100,367,587 outputs on 16,738,135 keys holding 7,164,754 BTC: 36.33 GWU, or 9,081 full blocks (63.1 days at 100% of block weight, 252.3 days at 25%). 90% of exposed value is reached in 4,141 blocks (28.8 d at 100%, 115.0 d at 25%) after spending 37.36M inputs, i.e. 324,818 inputs/day at 25% -- 28% of the 1.15M inputs/day the network actually sustained for 90 days in Dec 2024-Mar 2025. Hidden-key coins are not migrated at all before their first spend; that is the fourth decision, and it removes ~63M outputs from the critical path.

### Decisions (one each)

D1 Scope: exposed scripts only (P2PK, P2TR, and hash outputs whose key or script was revealed by an earlier spend). 7.16M BTC, 35.6% of the census amount. Hidden-key outputs stay until first spend ("Stage 0"), then pay to a P2MR output.
D2 Unit: one move per (class,key) pair, all same-key UTXOs batched. Census ratio 6.00 outputs/key; saves 49.3% of Stage-1 weight versus one output per move (94.1 d -> 63.1 d at 100%).
D3 Order: by class value-per-key, descending: P2PK 45.04 BTC/key, P2WSH 7.93, P2SH 1.07, P2WPKH 0.554, P2PKH 0.291, P2TR 0.0435, bare multisig 0.000027. Within a class, a wallet orders its own keys largest-first privately; no global UTXO sort.
D4 Stage 1 signature: the coin's existing ECDSA key. Single-input weight to a P2MR output: 62.7-166.8 vB per output by class (P2TR key path 62.7 vB, P2WPKH 77.6, P2WSH 115.9, P2SH 151.0, P2PK/P2PKH 160.3, bare multisig 166.8); mean 90.5 vB/output.
D5 Stage 2: first PQ spend of the consolidated P2MR output, SHRINCS stateful (548 B signature, 622 B witness, 786 WU input): 1,000 WU per key including tx overhead and one P2MR output = 16.74 GWU = 29.1 d at 100%. This is steady-state, not safety.
D6 Throughput checkpoints: class cumulative value 23.9% at 7 blocks, 34.4% at 61, 50.8% at 873 (6.1 d), 80.7% at 2,541 (17.6 d), 96.9% at 5,323 (37.0 d), 100% at 9,081 (63.1 d), all at 100% of block weight.
D7 Deadline: 90% of *active* exposed value (excluding keys that never sign) within 24 months of P2MR activation, 100% within 48 months, with public checkpoints at 6/12/24 months. Slip the BIP-361 Phase A height if <50% is reached at 24 months.
D8 Fee policy: no reserved lane and no priority rule. Wallets batch, use a 10 sat/vB cap, and anyone who cannot pay 5,426 sat (mean Stage-1 fee per key at 10 sat/vB) is moved by the Phase B rescue, not by the migration.
D9 Miner coordination: none for ordering. Miners only relay and validate P2MR after activation; no hard fork, no special block, no policy exception.
D10 Capacity assumption the plan depends on: 25% of block weight available at <=10 sat/vB for 252 days, i.e. 397,870 inputs/day, 35% of the sustained Dec 2024-Mar 2025 rate. At 100% the full sweep needs 1,591,481 inputs/day, 138% of that observed peak, which is why the plan does not assume full blocks.

### Interactions (the five cases)

signatures: D5 is 786 WU with SHRINCS stateful; ML-DSA-44 with a 2,420 B signature and 1,312 B key in the witness is 4,110 WU/key, so Stage 2 goes 29.1 -> 119.4 d and steady-state capacity to ~10.8% of a 442-WU P2TR payment. That makes Ali's ~10% right for ML-DSA-44 and wrong by 4.1x for SHRINCS. D3 also needs the new leaf to fit 6,000 B.
legacy: D1's exposed set is exactly BIP-361's target; D7 is the only place Phase A/B dates are set, and the 2.54M bare-multisig keys (68 BTC) are handed to Phase B because their mean 2,695 sat/key is below D8's fee.
no-fork: Stage 0 relies on commit-reveal/PQSB for the in-mempool window of a hidden-key spend; without it, migrate-on-spend is safe at rest but not in flight.
tradeoffs: P2MR activation gates D1; SegWit 612 d and Taproot 665 d from BIP to activation put earliest start in late 2028, so D7's 252-day sweep ends ~mid-2029 and Ali's "two years to move" only holds if the clock starts at activation.
Corallo group: their P2MR + SHRINCS/SLH-DSA + tapscript-signing drafts are D1's destination and D5's scheme; this plan adds only the ordering, the Stage-0 scope and the checkpoints. Nothing in it needs their Script integration for Stage 1, because Stage 1 signs with old keys.

Item I would change under a forced trade-off: D2. If signatures picks a lattice scheme over ~1 KB, I would stop consolidating the P2TR class (53.0M outputs, 3.1% of value, 5.11M keys) and hand it to Phase B rather than pay 90 extra days of Stage-2 capacity.

### What argues against it

1. The first tranche is the least movable: P2PK is 23.9% of exposed value but includes Satoshi-era coins (Lerner estimates ~1.1M BTC). If no P2PK key signs, the reachable ceiling is 76.1% and the 90% checkpoint can only be defined over active keys; 90% of the remaining value still lands inside P2PKH at ~5,400 blocks (37.5 d at 100%, 150 d at 25%).
2. Class order is not value-optimal: Presidio's value-weighted view reaches 90% in 16.6 full-block days (4.14 d at 25%) versus 28.8 here, 1.7x slower. The price buys no 100M-output sort and no address clustering.
3. The plan starts only when P2MR activates. If activation slips past the quantum horizon, Stage 0 is unsafe in flight and the whole 163,658,747-output set must move: at 25% that is ~1.5-2 years (Presidio's figure), not 252 days.
4. The fee bill is real: 908.1 BTC at 10 sat/vB, 3.2% of the 28,379 BTC subsidy mined over 63.1 days; at 100 sat/vB it is 9,081 BTC, 32%, and a fee war would strand the tail.
5. D2 assumes same-key batching is free of policy limits; a key with more than ~1,700 P2WPKH inputs must split, which adds transactions and ~1% weight.
6. D7's slippage rule is a social commitment, not consensus; if holders free-ride, the 24-month checkpoint fails and the plan degrades to BIP-361's rescue queue (1 BTC/block, ~25 years for a 1.7M BTC stranded set).

Numbers and the script that reproduces them: see the public write-up; census source is duncan0k/btc-exposure-index results/975019.
