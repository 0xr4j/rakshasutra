# Response to the pre-submission review of WP-01 revision 2

This answers [the review](external-review-WP01-rev2.md) point by point. Finding IDs are the review's own (T = technical,
N = numbers, I = inconsistency between the white paper and the book). Commits are on branch `fix/critical-review-items`
and in `main` once merged.

**Status:** **Fixed** means done and tested where it can be tested. **Addressed** means the text now states the problem
and its size, but the underlying limit remains. **Open** means not done, with the reason. **Reviewer error** means the
review was wrong.

**Summary.** All three critical findings are fixed. Of the major findings, most are fixed or addressed. Four stay open
because they need hardware, a terrain survey or new simulation work:
- measurements under a shelter;
- a terrain-based LoRa propagation model;
- capture in the collision model;
- per-frame freshness for SOS frames.

The PDFs in `docs/` were rebuilt with Tectonic 0.17 after these changes (white paper revision 3, 14 pages; book, 46 pages).

| Commit | What it did |
|---|---|
| `8e7c250` | Protocol version 5; correct DPDP text; disclaimer |
| `4204bdc` | SOS hardening; sensitivity, interference and SOS-diversity studies; confidence intervals |
| `8699d4e` | White paper revision 3 and book revised against the remaining findings |
| this commit | This response, the review itself, CHANGELOG |

## Critical

| ID | Finding | Status | What changed |
|---|---|---|---|
| I1 | WP §8 misquoted DPDP Act §9 ("tracking *for* behavioural monitoring") | **Fixed** `8e7c250` | §9(3) quoted correctly: tracking *or* behavioural monitoring of children. The DPDP Rules 2025 (Fourth Schedule) are cited. The paper says plainly that the system tracks children, and that whether an exemption applies is for counsel before any pilot. |
| T1 | The cleartext slot counter linked a band's pseudonyms across slots | **Fixed** `8e7c250` | The counter is no longer on air. The server recovers it at pairing by trying all 65,536 slots (`protocol.find_counter`, about 0.1 s). Tests: `test_no_counter_on_air_and_pairing_recovers_it`, `test_consecutive_slots_share_no_field`. **Remaining, documented:** a listener at a quiet pole may pair an identifier that vanishes with one that appears at the same moment. |
| T2 | The "tether lost" flag in clear let a stranger find a separated child | **Fixed** `8e7c250` | Status, role and battery are sealed with a synthetic nonce, so a change of any flag draws a fresh keystream. Only the SOS bit stays in clear, because a pole holds no key. Wake tokens use their own pseudonym. Tests: `test_tether_lost_flag_is_not_visible_to_a_listener`, `test_sos_header_bit_must_agree_with_the_sealed_status`. |

## Major

| ID | Finding | Status | What changed |
|---|---|---|---|
| T3 | SOS replay; SOS-budget denial of service | **Partly fixed** `4204bdc` | The pole's SOS budget is split, in Python and C: 10 a minute for pseudonyms it was already hearing and 10 for unheard ones. A flood of invented SOS frames cannot block a band standing near the pole (`test_sos_flood_…`, `test_sos_budget_split_matches`). The server flags an SOS that implies an impossible jump and still raises it. **Open:** a genuine SOS replayed nearby within its slot is accepted; closing it needs a fresh value in each SOS frame. |
| T4 | "Cell" treated as an isolated collision domain | **Addressed** `4204bdc` `8699d4e` | `sensitivity.interference()`: if a gateway hears 2 or 6 cells' poles, loss in the planned layout rises from 7.3% to 14.1% or 36.7% (upper bound, no capture). The papers now say the single-cell figures are not guaranteed to be pessimistic. **Open:** capture and multi-gateway reception are not modelled. |
| T5 | Class A comparison was a strawman | **Fixed** `8699d4e` | WP §6.1 and book §7.1 now say the 15 s batch and 90 s confirmation apply to both designs. A Class A pole gets a downlink window within ≤15 s, and Class B exists. The real gain is about 1 s against ≤15 s of downlink wait. |
| T6 | SOS latency ignored that several poles forward one alarm | **Fixed** `4204bdc` | `simulate_sos(forwarders=k)`. With 3 poles: first-attempt loss 1.2%, 99.9% within 4 s; with 1 pole (the paper's pessimistic case): 92%. |
| T10 | "Free space + one ridge" is not a mountain propagation model | **Open** | Still no range is claimed. This needs a terrain (DEM) link analysis from real gateway sites. |
| T11 | RSSI gates depend on body loss | **Fixed** `4204bdc` `8699d4e` | Gate table vs body loss: the −75 dBm gate is at 42 m (8 dB body loss), 22 m (14 dB) and 18 m (16 dB). The papers now say to calibrate the gates on site. |
| T12 | "Tether would have noticed within 20 s" was unsupported | **Fixed** `8699d4e` | Removed. The book says no time is claimed until the fixed tether is specified and simulated. |
| N1 | 57.6% stands for two different quantities | **Fixed** `8699d4e` | WP §5.3 says the coincidence was checked. |
| N2 | Headline surge is not the planned layout | **Fixed** `8699d4e` | The abstract names the 60-pole stress case, the planned layout (7.3%) and the interference bound (36.7%). |
| N3 | No tolerance rule for "reproduced"; EV figure chosen to match | **Fixed** `8699d4e` | The rule already existed in code (within 1%, or 5% for ranges read off a curve). It is now stated in `audit.py`, `AUDIT.md` and book Ch. 11. The EV sentence now says the first draft gave no crowd size and the audit uses 150. |
| N7 | 620 mAh nominal capacity ignores pulse and cold derating | **Addressed** `8699d4e` | Stated as an upper estimate until a cell is tested under the real pulse pattern. |
| N8 | No cost model beyond the band | **Addressed** | Listed under Limitations. **Open:** a CAPEX/OPEX table. |
| N10 | Monte Carlo without confidence intervals | **Fixed** `4204bdc` | 95% half-widths: ≤0.6 points on simulated loss, ±0.1 on SOS shares. The papers note that the formula and simulation gap (1.7 points) exceeds the noise, so it is a small systematic difference. |
| — | Miscitations: [9] and [11] cited as BLE-to-LoRaWAN proposals | **Fixed** `8699d4e` | They are now cited for LoRaWAN capacity, which is what they study. |
| — | Thin related work; missing key references | **Fixed** `8699d4e` | Added: Bor et al., Georgiou & Raza, Croce et al., Becker et al., DP-3T, Exposure Notification, Amazon Sidewalk, cuckoo filters, NDMA, LoRaWAN TS001, ESP32-S3 datasheet. The white paper now has 26 references. |
| — | Book had no inline citations | **Fixed** `8699d4e` | References are labelled and cited at the claims they support. |
| — | No sensitivity analysis | **Fixed** `4204bdc` | Range tornado: the exponent matters most (n = 2.6 → 71 m, below the 108 m spacing). With every value at its bad end at once: 23 m. Shown in WP §3.2 and book §4.5. |
| — | Strawman or infeasible baselines | **Addressed** `8699d4e` | The paper says why the over-length baselines are kept: to isolate what batching and the Bloom heartbeat each contribute. **Open:** piggybacked departures, Class B and LoRa TDoA as simulated baselines. |
| I2 | "Three" vs "six" design fixes | **Fixed** `8e7c250` `8699d4e` | WP abstract and book p. iv say six. |
| I3 | WP lacked the not-endorsed disclaimer | **Fixed** `8e7c250` | Added. |
| I4 | Book App. A cites first-draft section numbers | **Fixed (clarified)** `8699d4e` | The numbering is deliberate: the parameters are the first draft's design values. Book App. A and `AUDIT.md` now say so. |
| — | Ethics: ethics committee, oversight, e-waste | **Fixed** `8699d4e` | Added to WP §8 and book Ch. 10. |
| — | Funding and conflict-of-interest statement | **Open (author)** | Only the author can state these. Add them before submitting anywhere. |
| — | No measurements | **Open** | Needs hardware. The bench study in the book's §4.4 box is the next step. |

## Minor

| ID | Finding | Status |
|---|---|---|
| T7 | Static random address type used for a rotating address | **Fixed** `8e7c250`: non-resolvable private address |
| T8 | τ = 55 s inconsistent with 108 m spacing | **Addressed** `8699d4e`: stated as a stress value (about 86 s at 108 m) |
| T9 | MAPL omits the 3 dBi whip | **Fixed** `8699d4e`: stated as deliberate margin |
| T13 | No ropeway or helicopter edges in the route graph | **Addressed**: in Limitations; graph unchanged |
| T14 | nRF52 debug-lock bypass | **Open**: not yet discussed in the text |
| N4 | Audit categories (A39, A41) | **Open**: A41 needs the author to confirm the nRF52811 datasheet |
| N5 | Parent-tag life said to ignore the tag's own advertising | **Reviewer error**: `run_all.py` already adds the 1M PHY advertising current (`power.active_current_ua()`) to the scan current |
| N6 | Units missing in table headers | **Open** |
| N9 | 8 channels depends on network configuration | **Open** |
| I5, I6 | Table row naming; figure title says "Eq. 2" in the book | **Open**: needs figure regeneration with the project fonts |
| — | Overlapping labels in the airtime figure | **Open** |

## Second review

The second review ([second-review-WP01-rev3.md](second-review-WP01-rev3.md)) read revision 3 as a referee at a top
journal would. The author chose to act on items 3 to 6 of its plan. Numbers below come from `experiments/run_all.py`
and are the same macros the papers use.

| ID | Weakness | Status | What changed |
|---|---|---|---|
| W1 | No empirical evidence | **Open** | Needs a bench measurement under one shed. Nothing in this round replaces it. |
| W2 | Two of five contributions not shown to work | **Fixed** | The "alerts" contribution is removed. The tether and wake token are described as designed but not claimed. Contributions are now: the protocol, the split-antenna pole, the capacity and coverage model, and the operational evaluation. |
| W3 | Home-made sealing, no security argument | **Addressed** | "Why the sealing is safe" (WP §4, book Ch. 4) maps the frame onto SIV-style deterministic authenticated encryption (Rogaway and Shrimpton 2006; RFC 5297): the nonce is a PRF of the content, so equal contents give equal ciphertexts and nothing else leaks. The 16-bit nonce collision bound is q(q−1)/2^17: 4.6×10⁻⁵ for 3 distinct contents per slot, 6.9×10⁻⁴ for 10. `protocol.nonce_collision_bound()` computes it and is tested. AES-CCM would need a counter on air or a 7 to 13 byte nonce, which the 15-byte frame cannot carry. There is still no formal proof. |
| W4 | Unlinkability asserted, not measured | **Open** | A linking attack using rotation timing and RSSI is not yet simulated. |
| W5 | Capacity spans a factor of five | **Fixed** | `capture.py` models LoRa capture with the 6 dB rule and log-normal received-power spread. In closed form, loss is 1 − exp(−E(1−q_own) − E_far(1−q_far)), and a Monte Carlo agrees to within 0.7 points. Planned loss with capture: 5.2% (1 cell), 7.8% (2 cells), 17.4% (6 cells, 14.5–18.4% over 4–12 dB spread). Results are in `results/capture.csv`. Not ns-3; multi-gateway reception is still not modelled. |
| W6 | No operational metric | **Fixed** | `locate.py`, with results in `results/locate.csv` and `results/separation.csv`. In the planned layout over 4,000 walks, the location error is median 46 m and p95 127 m (42 m with no radio loss). The picture's age is median 59 s and p95 134 s. Two unseen chunks in a row happen at 0.49% of poles. Separation over 100 full family walks: flagged on 100% of them, median 113 s, p95 150 s. The study also found false separation alarms (0.7 per family-hour without confirmation), so the control room now takes an optional confirmation delay. At 30 s it gives 4 false alarms and a median of 150 s; at 60 s, 4 and 212 s. |
| W7 | Weak baselines | **Open** | |
| W8 | Scale not derived from footfall | **Open** | |
| W9 | Prior-publication risk from the CC-BY book | **Disclose** | The author should say in the cover letter that the book shares figures with the paper. |
| W10 | Presentation | **Fixed** | The title is cut from 25 words to 14. A funding, competing-interests and availability statement is added: no funding, no competing interests, MIT for code and CC BY for text. A separate evaluation section is still not split out. |

## Third review

The third review ([third-review-full-audit.md](third-review-full-audit.md)) read the code, the white paper and the
book line by line and reproduced each code defect by running the code. All of them are fixed, and each has a
regression test: `tests/test_third_review.py`, plus a C-against-Python test in `tests/test_firmware.py`. Numbers
below are the generated macros the papers use.

| ID | Finding | Status | What changed |
|---|---|---|---|
| C1 | A forged SOS that copied a band's pseudonym blocked the real SOS at that pole for 90 s | **Fixed** | `edge.py` and `rs_core.c` remember a forwarded SOS by pseudonym **and** MIC. A sustained flood of copied pseudonyms can still use up a pole's budget; this is stated as a limit. |
| C2 | 48.7% of wake tokens were rejected by the band | **Fixed** | The registry keeps the slot each band's latest report resolved under (`Registry.current_slots`). The server sends a token for that slot and the next. |
| C3 | Control-room crash when a family member had never been located | **Fixed** | Members without a location are skipped. |
| M1 | "A MIC in the tuple would close replay" | **Corrected** | Both documents now say that it would not, and what would. |
| M2 | Tuple status bits can be flipped without the key | **Fixed (server) / stated** | `Result.verified` is False for tuples. The server acts only on verified frames. The 9-byte tuple that would give a 16-bit check is described as an option. |
| M3 | Coverage criterion unstated | **Fixed** | Stated: half the spacing (54 m) to reach one pole, the full spacing to reach two (`results/coverage.csv`). At n = 2.6, Coded PHY (71 m) still reaches one pole; 1M PHY (38 m) reaches none. The battery cost of Coded PHY is stated. |
| M4 | SOS copies treated as independent | **Fixed** | `simulate_sos` lets copies collide with each other. Poles wait a random 0 to 500 ms before forwarding. Three poles: first attempt lost 3.3% (not 1.2%), 98.4% within 4 s; with no wait, 10.0%. Acknowledgements are discussed: a lost one costs a repeat, not delay. |
| M5 | Residual false separations; abstract quoted the unconfirmed delay | **Fixed / stated** | The server marks a location stale when its pole's heartbeat no longer lists the band, and flags no separation on a stale location. With confirmation 0 s: 6 false alarms in 19 family-hours (95% interval 2.2–13.1). With 30 s: 1 (0.0–5.6), median delay 150 s. The residual is about 104 an hour across 2,000 families, so the papers now call a separation alarm a prompt, not an emergency. The abstract quotes the 30 s figure. |
| M6 | Coded PHY extended-advertising scan cost ignored | **Fixed** | `kinematics.crowd_clear` counts primary collisions, the time spent following AuxPtr, and auxiliary collisions. EV capture: 97.1% with 150 others in range, 83.7% with 300 (was 99.7% and 95.0%). |
| M7 | Capture model without a timing condition | **Fixed** | A stronger frame is captured only if it starts within 3 symbols of a weaker frame that began first (ASSUMED). Planned layout: 6.4% / 11.3% / 28.2% for 1 / 2 / 6 cells; without the timing rule, 5.3% / 8.0% / 17.8%. The Monte Carlo applies the same rule. |
| M8 | Pole sketch delayed SOS behind other uplinks | **Fixed** | SOS has its own queue, which is served first, and gets the random forwarding wait. Only one routine uplink is sent per pass of `loop()`. The comment is corrected. Still not compiled or run on hardware. |
| M9 | Site facts without sources | **Fixed** | The pilgrim count is cited (Shrine Board yatra statistics; All India Radio, 1 January 2025). Who is most likely to be separated, the shelter size and the wristband cost are labelled as assumptions. "Poles already standing" is removed. |
| m1 | Window explained by drift | **Corrected** | The pairing phase is named as the main reason. |
| m2 | "not which band they belong to" | **Corrected** | |
| m3 | "No personal data are broadcast" | **Corrected** | "Nothing identifies a person without the server's keys", plus a note on DPDP. |
| m4 | A26 "reproduced" by choice of crowd | **Fixed** | Now open. |
| m5 | "No number is typed by hand" | **Fixed** | The book's typed results are now generated macros (poles that heard the SOS, their spread, 113 m, 1.1 km, arrivals per flush, the tether ratio). The claim now covers results, not worked examples. |
| m6 | "twenty-five times" the band's budget | **Corrected** | Now compared with the Coded PHY budget: 6.6 times. |
| m7 | README test time | **Corrected** | |
| m8 | Bloom probes could collapse | **Fixed** | The second hash is forced odd in Python, C and the site demo. |
| m9 | Status changes reach the server late | **Stated** | The book and code comments say so. |
| m10 | Rotation re-arrivals not counted | **Fixed** | Arrival rate is N(1/τ + 1/900)/K in Python, the cell simulation and the browser kernel. Capacity figures rise slightly: 31.5% / 22.0% at 3,000 wearables. |
| m11 | Maximum over parents | **Fixed** | Maximum over bands of the minimum over parents. |
| m12 | Wearable behaviour stated as fact | **Corrected** | "is specified to". |
| m13 | Partly circular Monte Carlo | **Stated** | Unchanged in code. The EV simulation now uses the same crowd model as the formula, and the papers call it a check of the arithmetic. |
| m14 | PRF citation | **Fixed** | Iwata and Kurosawa, OMAC (FSE 2003). |
| m15 | "uplink every 15 s" | **Corrected** | |
| m16 | Wake-token latency | **Estimated** | With tokens repeated every 20 ms, a 5 ms window catches one 19% of the time; the median wait is about 16 s. |

## Fourth review

The fourth review ([fourth-review.md](fourth-review.md)) re-read the third round's changes, the papers and the website.
It found no defect that changes a conclusion. Each code finding has a regression test in
`tests/test_fourth_review.py`.

| ID | Finding | Status | What changed |
|---|---|---|---|
| F1 | The SOS timing left out the pole's forwarding wait when only one pole forwards, and in the end-to-end walk | **Fixed** | Every simulated SOS copy waits, including a lone pole's. With the wait counted, 0–500 ms cut a lone pole's share within 4 s from about 90% to 84%, because a repeat after a lost first attempt then lands just past 4 s. So the wait is now 0–200 ms (`sos_forward_jitter_s`; sketch updated), which costs about a point with one pole and still separates copies from several. The walk draws the wait from its own random stream, so the separation study's draws are unchanged. The headline SOS figures now include the wait. |
| F2 | A replayed older frame moved the server's idea of the band's slot backwards | **Fixed** | `last_slot` only moves forward, compared modulo 2^16 so that the counter's wrap still counts as forward. |
| F3 | The papers said the server "shows the attack" when a pole is flooded with forged SOS frames; nothing did | **Fixed** | The server raises one `SOS_FLOOD` event for a pole that reports five forged frames within a minute, at most every five minutes. Both papers say so. |
| F4 | Stale claims on the website | **Fixed** | The homepage was rebuilt. Pilgrim count as cited, the RFID card as described in the papers, the coverage criterion on an interactive range chart, and every result taken from the generated numbers. |

## Build notes

- **PDFs.** Both were compiled with Tectonic 0.17 (a self-contained XeTeX engine) rather than the `latexmk` setup in
  the Makefile. They compile with no errors and no undefined references, and were read through after the build. Fonts
  may differ slightly from a TeX Live build; rebuilding with `make whitepaper book` reproduces them from source.
- **Figures** were regenerated after the third review, because their data changed. The project font (Inter) is not
  installed on the build machine, so they render in DejaVu Sans; rebuilding with Inter installed restores the look.
  Icons and the social card were not regenerated.
