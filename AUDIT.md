# Reproduction audit

Every checkable number in the first draft of White Paper WP-01 (October 2026), recomputed by the code in this
repository from the paper's own equations and parameters. The revised paper and the book use the model's
numbers. This file is written by `generated/make_numbers.py` from `results/audit.json`; run
`rakshasutra audit --results results/summary.json` to print it.

**42 claims: 15 reproduced, 16 differ, 6 need a design fix, 5 are open.** Nothing here has been measured; every value is calculated or simulated.

**The rule for a verdict is fixed in code** (`src/rakshasutra/audit.py`): a number is *reproduced* if the model is
within 1% of the first draft's figure, or within 5% for the three Bluetooth ranges, which the first draft read
off a curve; otherwise it *differs*. The Section column gives the first draft's section numbers, since that is
the document audited; revision 3 of the paper is numbered differently.

**After four review rounds:** 15 stand, 17 are corrected in the revised paper, 2 are fixed in the design or the code, 2 have a fix specified but not built, and 6 are still open. The last column says which.

| | Section | Claim | First draft | This model | Verdict | After four reviews |
|---|---|---|---|---|---|---|
| A01 | V-A | Time on air, SOS frame (15 B, SF7) | 66.82 | 66.82 ms | ✅ reproduced | stands |
| A02 | V-A | Time on air, Bloom heartbeat (64 B, SF7) | 138.5 | 138.5 ms | ✅ reproduced | stands |
| A03 | V-A | Time on air, 25-tag chunk (200 B, SF7) | 338.18 | 338.18 ms | ✅ reproduced | stands |
| A04 | V-B | Pseudonyms that fit one raw 222-byte list | 55 | 55 IDs | ✅ reproduced | stands |
| A05 | III-B | Maximum allowable LoRa path loss, whip above the roof | 145.4 | 145.4 dB | ✅ reproduced | stands |
| A06 | III-B | BLE Coded PHY margin at 50 m, heavy crowd | 28.6 | 20.3 dB | ✏️ differs | corrected |
| A07 | VI-A | BLE range at 98% delivery, pole above the roof, 1M PHY, +4 dBm | 4.2 | 4.1 m | ✅ reproduced | stands |
| A08 | VI-A | BLE range at 98% delivery, pole under the roof, 1M PHY | 28.5 | 82.2 m | ✏️ differs | corrected |
| A09 | VI-A | BLE range at 98% delivery, pole under the roof, Coded PHY | 92.0 | 174.0 m | ✏️ differs | corrected |
| A10 | VI-A | LoRa range, whip above the roof | 5.4-8.8 km | 16.1 dB margin at 8 km  | ❓ open | still open |
| A11 | VI-A | LoRa range, antenna under the roof | 0.85 km | -4.4 dB margin at 8 km  | ❓ open | still open |
| A12 | VI-B | Uplink loss, raw forwarding, 500 tags in the cell | 97.7 | 97.1 % | ✅ reproduced | stands |
| A13 | VI-B | Uplink loss, raw forwarding, 3,000 tags in the cell | 100.0 | 100.0 % | ✅ reproduced | stands |
| A14 | VI-B | Uplink loss, single-event arrivals, 500 tags in the cell | 12.2 | 14.8 % | ✏️ differs | corrected |
| A15 | VI-B | Uplink loss, single-event arrivals, 3,000 tags in the cell | 54.2 | 59.6 % | ✏️ differs | corrected |
| A16 | VI-B | Uplink loss, 15 s batching, 500 tags in the cell | 5.8 | 8.8 % | ✏️ differs | corrected |
| A17 | VI-B | Uplink loss, 15 s batching, 3,000 tags in the cell | 22.1 | 26.0 % | ✏️ differs | corrected |
| A18 | VI-B | Uplink loss, Rakshasutra, 500 tags in the cell | 4.1 | 14.7 % | ✏️ differs | corrected |
| A19 | VI-B | Uplink loss, Rakshasutra, 3,000 tags in the cell | 15.8 | 31.5 % | ✏️ differs | corrected |
| A20 | VI-B | Uplink loss, Rakshasutra without departure lists, 3,000 tags | 15.8 | 22.0 % | 🔧 design fix | fixed |
| A21 | Abstract | Reduction in LoRa airtime, 3,000 tags | 82.4 | 58.2 % | ✏️ differs | corrected |
| A22 | VI-B | Uplink loss in the deployed layout, 5,000 tags on the trek | < 6 | 11.3 % | ✏️ differs | corrected |
| A23 | V-C | Class A worst-case alert delay | 173 | 173.0 s | ✅ reproduced | stands |
| A24 | V-C | Distance walked during that delay | 215 | 216 m | ✅ reproduced | stands |
| A25 | V-C | Time an EV passenger spends in a 25 m core zone | 4.5 | 4.5 s | ✅ reproduced | stands |
| A26 | V-C | EV capture with one decoded frame required | 99.4 | 97.1% with 150 in range  | ❓ open | still open |
| A27 | V-C | Tether: chance one 5 ms scan hears the child's band | assumed 1 | 0.48 % | 🔧 design fix | still open |
| A28 | V-C | Tether: separation at which the alert sounds | 25-30 m | 174 m  | 🔧 design fix | fix specified |
| A29 | VI-C | Mean current on the trek (Table V) | 29.74 | 29.74 uA | ✅ reproduced | stands |
| A30 | VI-C | Battery life at 25 C, from Table V | 14.2 | 48.2 months | ✏️ differs | corrected |
| A31 | VI-C | Battery life at -5 C, from Table V | 11.1 | 33.8 months | ✏️ differs | corrected |
| A32 | VI-C | Transmit time per advertisement on Coded PHY | 1.25 | 5.95 ms | ✏️ differs | corrected |
| A33 | VI-C | Supply during an unbuffered buzzer pulse at -5 C | 1.61 | 1.61 V | ✅ reproduced | stands |
| A34 | VI-C | Supply during the pulse with the 100 uF capacitor | 2.68 | 1.61 V | 🔧 design fix | fix specified |
| A35 | IV-E | Chance of forging an SOS in one try | 2.33e-10 | 2.33e-10  | ✅ reproduced | stands |
| A36 | IV-E | Chance of forging a wake token in one try | 5.96e-08 | 5.96e-08  | ✅ reproduced | stands |
| A37 | IV-D | Pseudonyms are unique in the lookup table | assumed | 10% chance of a clash  | 🔧 design fix | fixed |
| A38 | IV-A | Replayed frames are rejected | all | outside the 3-slot window  | 🔧 design fix | still open |
| A39 | V-B | Bloom heartbeat false-positive rate | not stated | 1.6% at 50 tags, 57% at 300  | ❓ open | corrected |
| A40 | III-A | Pole spacing on the LoRa tracks | 25-100 m | 108 m  | ✏️ differs | corrected |
| A41 | III-B | Wearable transmit power on the nRF52811 | +8 dBm | +4 dBm  | ❓ open | still open |
| A42 | Abstract | SOS reaches the control room within 4 s (3,000-tag surge) | all | 89% (median 0.7 s)  | ✏️ differs | corrected |

## Notes

- **A06** Eq. 2 with the stated parameters gives 20.3 dB. The first draft's figure needs 8.3 dB of antenna gain that the paper does not specify.
- **A08** Eq. 2 gives a longer range than the first draft's table. What range is needed depends on the criterion: half the pole spacing to reach one pole from anywhere, the full spacing to reach two.
- **A09** Eq. 2 gives a longer range than the first draft's table. What range is needed depends on the criterion: half the pole spacing to reach one pole from anywhere, the full spacing to reach two.
- **A10** The paper states no pole-to-gateway path-loss model, so a range cannot be recomputed. With free-space loss and one assumed 20 dB ridge the split antenna keeps a positive margin at 8 km.
- **A11** Same model: the 18.4 dB roof loss and 3 dB body loss leave a negative margin at 8 km.
- **A12** Same order of magnitude; the paper does not give the size of a forwarded ping (7 B assumed here).
- **A13** Same order of magnitude; the paper does not give the size of a forwarded ping (7 B assumed here).
- **A14** The first draft counted arrivals only; the model also counts the 60 s raw heartbeat.
- **A15** The first draft counted arrivals only; the model also counts the 60 s raw heartbeat.
- **A16** The first draft counted arrivals only; the model also counts the 60 s raw heartbeat.
- **A17** The first draft counted arrivals only; the model also counts the 60 s raw heartbeat.
- **A18** The model counts all three streams of Algorithm 2: arrival chunks, departure lists and the Bloom heartbeat. The first draft's figures are not reached by any of them.
- **A19** The model counts all three streams of Algorithm 2: arrival chunks, departure lists and the Bloom heartbeat. The first draft's figures are not reached by any of them.
- **A20** Departure lists (FPort 2) cost more airtime than the Bloom heartbeat saves. Dropping them, and inferring departure from the next arrival and the heartbeat, cuts the load by a third.
- **A21** Against single-event forwarding. Without departure lists the reduction is 72.5%.
- **A22** 637 tags and 32 poles per gateway cell.
- **A26** The first draft gave no crowd size, so its figure cannot be checked: any value can be matched by choosing the crowd. With the cost of following extended advertisements (third review) the model gives this with 150 other wearables in range of the pole and 83.7% with 300.
- **A27** A 5 ms window every 5 s almost never coincides with an advertisement sent every 800 ms: four scans in a row all miss 98% of the time with the child beside the parent. A window of 811 ms cannot miss; it costs 746 uA.
- **A28** Losing the signal happens at the edge of radio range, not at 25-30 m. To alert at 30 m the parent tag must treat an RSSI below about -78 dBm as a miss.
- **A30** Table V as printed gives a much longer life than the first draft stated.
- **A31** As above.
- **A32** 1.25 ms fits a 1M PHY event. On Coded PHY S=8 the same 15 bytes take 5.95 ms, which gives 12.8 months at 25 C and 9.0 months at -5 C.
- **A34** 100 uF behind 42 ohm has a time constant of 4.2 ms, far shorter than the 100 ms pulse, so it does not hold the supply up. Either the capacitor must be at least 895 uF or the pulse current at most 29.8 mA.
- **A37** With 10,000 tags and a three-slot window, two entries share a 32-bit pseudonym about one time in ten. The table therefore maps a pseudonym to a list. Since protocol version 5 the counter is not on air: a whole frame is separated by its MIC, and an unsigned arrival tuple that matches two bands is dropped as ambiguous.
- **A38** Arrival tuples carry no MIC and poles hold no keys, so a frame replayed at another pole within its own slot window (up to 45 minutes) is accepted as a sighting. Only SOS frames are fully verified.
- **A39** 64 bytes hold about 78 wearables at a 5% error rate. Dense hub poles are on fibre and can send a larger filter.
- **A40** 195 poles over 21.0 km of track is one pole per 108 m. Still inside the Coded PHY range of Eq. 2.
- **A41** The nRF52811 is specified up to +4 dBm. +8 dBm needs a part such as the nRF52820 or nRF52833. To be confirmed against the datasheet before the bill of materials is fixed.
- **A42** Simulation. The first LoRa attempt is lost 23% of the time under the surge, and a repeat waits an assumed 3 s. On fibre poles every SOS arrives in under a second.

## Where each claim stands now

- **A10** still open: No path-loss model for the valley; needs a terrain survey or a measurement.
- **A11** still open: As A10. The split antenna is kept because it removes the roof loss either way.
- **A20** fixed: Departure lists are dropped from the recommended design; the model and the code support it.
- **A26** still open: The first draft gave no crowd size. The model now states the figure for 150 and 300 in range, including the cost of following extended advertisements.
- **A27** still open: Synchronised scanning is the planned fix and is not yet specified or simulated.
- **A28** fix specified: An RSSI gate of about -78 dBm is specified; the tether itself is not built.
- **A34** fix specified: At least 895 uF, or a pulse under 29.8 mA; not yet built or measured.
- **A37** fixed: The server keeps a list per identifier: a whole frame is separated by its MIC, an ambiguous tuple is dropped. Tested.
- **A38** still open: Partly addressed: alarms are fully verified and impossible jumps are flagged, but an ordinary sighting can still be replayed inside its slot window. Stated as a limit.
- **A39** corrected: The first draft did not state it; the revised paper computes and states it.
- **A41** still open: The radio chip is still to be chosen against its datasheet.

## What the verdicts mean

- **reproduced**: the model gives the first draft's number.
- **differs**: the model gives a different number; the revised paper uses the model's.
- **design fix**: the mechanism does not work as first specified; the note says what does.
- **open**: cannot be settled by calculation; it needs a datasheet check or a measurement.
