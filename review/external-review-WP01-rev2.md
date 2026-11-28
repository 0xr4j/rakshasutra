# Review of the Rakshasutra white paper and book

> **What this document is.** An AI-assisted pre-submission review (Claude, by Anthropic), commissioned by the author
> in November 2026 and written in the style of a journal review panel. It is **not** a peer review by a journal or by
> named human referees. It reviewed WP-01 **revision 2** and the first edition of the book. Most findings have since
> been acted on; see [RESPONSE.md](RESPONSE.md) for what changed, what did not, and where the review itself was wrong.
> Venue facts in Part 5 were checked by web search on 23–24 November 2026 and will go out of date.

**Documents reviewed in full**

- **WP** = *Rakshasutra: a privacy-preserving, edge-filtered BLE and LoRaWAN architecture…*, White Paper WP-01, revision 2, November 2026, 11 pages.
- **BK** = *A Thread Through the Crowd*, first edition, November 2026, self-published, 43 pages (front matter i–viii, chapters 1–12, appendices A–C).

**Which one is the "journal paper"?** You described one document as a journal paper. Neither is one. BK is a self-published monograph with a cover, preface, "study in numbers" page and blank pages, and its chapters contain **no inline citations at all**. WP is closer to a conference or journal manuscript, but it is labelled "white paper, not peer reviewed". In Part 4 I review **BK as the "journal paper"** because that is how you framed it. Throughout, I say what a submittable manuscript should take from each document.

**Labels used:** **[Obs]** means I saw it in your text. **[Opinion]** is my judgement. **[Check]** means I recomputed it myself. **[Unverified]** means I could not confirm it.

---

## PART 1: Understanding the work

### 1.1 Summaries

**WP (white paper)**
- **Problem:** finding separated children and elders on the 22.5 km Vaishno Devi route. Phones there are congested, shadowed or banned, steel shelters block radio, and the RFID cards are only read at gates.
- **Approach:** a coin-cell BLE band sends a 15-byte signed advertisement whose pseudonym rotates. ESP32-S3 + SX1262 poles mounted under the roof filter what they hear at the edge and forward it over LoRaWAN IN865. The design adds a Bloom-filter heartbeat, Class C wake tokens, and a parent-tag tether.
- **Claimed contribution:** the frame and protocol, the edge filter with bounded airtime, the alert layers, EV capture, the split-antenna pole, and an "executable audit".
- **Claimed results (all calculated or simulated, none measured):** 30.5% frame loss as specified (21.3% without departure lists) against 57.6% for one uplink per arrival at 3,000 wearables per cell; SOS median 0.5 s, 92% within 4 s; battery 9.0–12.8 months on Coded PHY.

**BK (book)**
- Covers the same system as WP, written as a tutorial for students, with derivations: time on air, ALOHA, Bloom false-positive rate, RC droop, Coded PHY timing.
- Adds a 42-item audit of the *first* draft: 16 reproduced, 16 differ, 6 need a design fix, 4 open.
- Adds a 97-parameter table, one end-to-end family simulation, reproduction instructions, and a description of 104 tests.
- Its claimed contribution is honesty and reproducibility. It explicitly says "0 measurements".

### 1.2 Field, sub-field and type

| | WP | BK |
|---|---|---|
| Field | Networking / IoT | Networking / IoT |
| Sub-field | LPWAN (LoRaWAN) capacity; BLE beacon privacy; crowd-safety systems | Same, plus embedded power design |
| Type | **Design and analytical model** (systems design paper, simulation-only) | **Technical report / monograph**: design + tutorial + reproducibility audit |
| Closest genres | IEEE Access "system design" paper; workshop paper | Technical report, thesis chapter, extended preprint |

### 1.3 How the two relate: overlap, inconsistency and self-plagiarism risk

**[Obs] Heavy duplication.** BK reuses WP material verbatim or near-verbatim:
- WP Table 1 appears as BK Table 1.1, Table 2 as BK 4.1, Table 4 as BK 6.1, and Table 5 as BK 8.1.
- All four WP figures reappear (Fig 1→4.1, Fig 2→6.1, Fig 3→7.1, Fig 4→8.1).
- Algorithm 2, the threat model, the key-derivation equations, and the law/ethics text are shared.

BK is a superset of WP plus derivations and the audit. **[Opinion]** They are complementary in purpose (short brief vs. full record) but **redundant in content**.

**Inconsistencies between the two:**

| # | WP says | BK says | Severity |
|---|---|---|---|
| I1 | §8: DPDP §9 "forbids tracking **for** behavioural monitoring or advertising" | Ch.10: "prohibits **tracking or** behavioural monitoring of children" (correct), with a legal caveat | **Critical** (WP misstates the law in your favour) |
| I2 | Abstract: "three mechanisms … do not work" | §9 and BK Ch.11: **6** "design fix" items (A20, A27, A28, A34, A37, A38); BK p.iv lists three *different* ones | Major |
| I3 | No disclaimer that the Shrine Board did not endorse the work | BK p.2 has the disclaimer | Major (reputational/legal) |
| I4 | Sections numbered 3.1, 5.2; Table 3 is the payload; Table 5 is power | BK Appendix A cites "WP-01 Sec. III-A", "Table III", "Table V", "Algorithm 2, line 12", i.e. **first-draft numbering** that does not exist in rev 2 | Major (breaks traceability) |
| I5 | Table 1 has a "Resists stalking **and replay**" row | Table 1.1 has only "Privacy" | Minor |
| I6 | Fig. 1 title "from Eq. 2" | BK Fig 4.1 keeps "Eq. 2", but in BK it is Eq. 4.1 | Minor |

**Self-plagiarism risk [Opinion]:** low while both stay self-published preprints. It becomes **high** if you submit a manuscript built from them. Because BK is CC-BY, carries a version label and shares the figures and tables, some editors will treat it as *prior publication*, not a preprint. To manage this:
1. Post WP and BK as preprints with DOIs (TechRxiv/Zenodo).
2. Cite them in the submission and disclose them in the cover letter.
3. Make the journal paper's contribution something neither contains, ideally **measurements** and a fixed protocol.

---

## PART 2: Detailed review of each document

Scores are out of 10. Problems cite the location.

### 2.1 Novelty and originality. WP 5, BK 5
*Justification:* each part exists in prior work. The combination and the application are new; the mechanisms are not.
- [Obs] Rotating BLE identifiers derived with AES under a per-device key every 10–20 min are exactly the Google/Apple Exposure Notification and DP-3T design (2020). **Neither document cites them.** This is the closest prior work to Contribution 1 (WP p.2).
- [Obs] BLE beacons combined with a sub-GHz LPWAN backhaul already exist in deployed form, for example Amazon Sidewalk (BLE + 900 MHz FSK/CSS). It is not cited.
- [Obs] Bloom-filter presence digests are textbook. Cuckoo/XOR filters (better false-positive rate per bit) are not discussed (WP §5.2, BK §6.5).
- **What is new:** (a) the airtime-bounded "report once + fixed-size digest" pole policy; (b) the split-antenna pole under GI roofing; (c) the audit methodology itself. Claim these three explicitly. Do not lead with the crypto.

### 2.2 Significance and impact. WP 6, BK 6
*Justification:* the use case is real and humane, but nothing shows the problem's size or that the system would change outcomes.
- [Obs] WP §1: "Children under twelve and people over sixty are the most likely to be separated", with no source and no numbers on separations, search times or harm. Without a base rate, nobody can judge the impact.
- [Obs] The footfall figure of 9.5–10 M/yr is uncited (WP §1, BK §1.1).
- The real beneficiaries (shrine boards, mass-gathering operators such as Kumbh and Hajj, construction or tunnel sites per WP §10) are named but not engaged.

### 2.3 Problem definition and motivation. WP 7, BK 8
*Justification:* the four constraints are clear and well scoped (WP §1, BK §1.2). BK's six research questions (§1.4) are good.
- Missing: an **operational success metric**. The documents optimise frame loss, but the user-facing metric is "time to locate a separated person" or "P(person unlocatable for > X min)". Neither is defined.
- Concurrency N is never derived from footfall. The "3,000 in a cell" surge (WP abstract) and "5,000 on the route" (WP §5.3) are asserted, not computed from arrivals, dwell time and the share of pilgrims who get a band.

### 2.4 Literature review and positioning. WP 2, BK 2
*Justification:* related work is one paragraph (WP §2) or half a page with no citations (BK §1.3). Two WP citations are misattributed.
- [Obs] **Miscitation (Major):** WP §2 cites [9] Augustin et al. and [11] Adelantado et al. as "Earlier BLE-to-LoRaWAN proposals". Both are general LoRa/LoRaWAN studies, not BLE-to-LoRaWAN proposals. A reviewer who knows them will notice immediately.
- [Obs] WP [10] Centenaro and [13] nRF52811 are in the reference list but never cited in the text.
- [Obs] WP §3.2 attributes "sensitivity −103 dBm" to [4] (Bluetooth Core Spec). The spec does not give that number; the ESP32-S3 datasheet does.
- [Obs] BK has 17 references and **no inline citation anywhere** in Ch.1–12.

**Missing key references.** I am confident these exist; check the exact details before citing.

| Area | Reference |
|---|---|
| LoRa scalability with capture and SF effects | Bor, Roedig, Voigt, Alonso, "Do LoRa Low-Power Wide-Area Networks Scale?", ACM MSWiM 2016 |
| | Georgiou & Raza, "Low Power Wide Area Network Analysis: Can LoRa Scale?", IEEE Wireless Commun. Letters 6(2), 2017 |
| | Magrin, Centenaro, Vangelista, "Performance evaluation of LoRa networks in a smart city scenario", IEEE ICC 2017 |
| | Croce et al., "Impact of LoRa Imperfect Orthogonality…", IEEE Commun. Letters 22(4), 2018 |
| Rotating-identifier privacy | Troncoso et al., DP-3T white paper (arXiv 2005.12273, 2020) |
| | Apple/Google Exposure Notification cryptography specification (2020) |
| | Becker, Li, Starobinski, "Tracking Anonymized Bluetooth Devices", PoPETs 2019(3): linking rotating BLE addresses through payload fields and rotation timing, **directly relevant to your counter and battery byte** |
| Approximate membership | Fan, Andersen, Kaminsky, Mitzenmacher, "Cuckoo Filter: Practically Better Than Bloom", CoNEXT 2014 |
| Crowd management in India | NDMA (2014), *Managing Crowds at Events and Venues of Mass Gathering* |
| Hajj crowd technology | Felemban et al., "Digital Revolution for Hajj Crowd Management: A Technology Survey", IEEE Access, 2020 [Unverified exact details] |
| Alternatives | LoRaWAN **Class B**; LoRa TDoA geolocation; GNSS+LoRaWAN worker badges; BLE Mesh / Periodic Advertising with Responses (BT 5.4) |

### 2.5 Technical soundness. WP 5, BK 6
*Justification:* the arithmetic is careful and I reproduced it (see 2.8). Several **design-level** flaws are not acknowledged, and some of them undermine the headline privacy and capacity claims.

**T1. The cleartext counter defeats the rotating pseudonym. Critical.**
- [Obs] Bytes 3–4 send the slot counter `c` in clear (WP Table 3).
- `c` = slots since the band booted, so each band's `c` is effectively a **device-age fingerprint** that increases by exactly 1 every 900 s.
- An eavesdropper sees ID₁ with c=4117 and, 15 min later, ID₂ with c=4118. With thousands of bands booted at different times, most counters are unique, so linking across slots is trivial.
- The radio address also changes at a device-specific phase. B_mv (battery) is a slowly varying quasi-identifier, and the role bit is in clear. This is the Becker et al. 2019 attack class.
- BK §3.6 mentions it ("a counter that happens to be unusual could help link slots"), but **"happens to be unusual" understates it: it is the normal case.** WP §4.5 claims unlinkability against A1 without this caveat.
- **Fix:** the server already tracks ĉ±1 per band (WP Eq. 6). Send no counter, or only its low 1–2 bits, and let the server trial-match 3 candidates. Also align slot boundaries to a global epoch written at pairing, and quantise or encrypt B_mv.

**T2. The "tether lost" flag is broadcast in clear. Critical (child safety).**
- [Obs] F_stat bit 1 is "tether lost" (WP Table 3).
- Any phone with a BLE scanner app can find advertisements announcing "this child has just been separated from their guardian" and **home in by RSSI**. The wake token (BK §7.3) also contains the band's current Rolling_ID in clear, which marks that band as the target of a search.
- For a child-safety system, that is the worst information to leak to adversary A1, the stalker.
- **Fix:** encrypt F_stat except possibly the SOS bit, for example by XOR with a keystream from CMAC(Ku, 0x05‖c). Address wake tokens with a *separate* derived ID that does not appear in the band's advertisements.

**T3. SOS replay and SOS-budget denial of service. Major.**
- [Obs] WP §4.5: "Unforgeable alarms against A2 and A3". But a *genuine* SOS frame replayed inside its 3-slot window has a valid MIC and is accepted. The frame has no per-frame freshness.
- Separately, Algorithm 2 step 2 forwards only "fewer than 10 SOS … this minute" per pole, and the pole cannot verify MICs.
- An attacker broadcasting ≥10 junk SOS frames a minute (using sniffed Rolling_IDs) **exhausts the pole's SOS budget and suppresses real SOS**. This availability attack is not discussed anywhere.
- Also, "800 years" (BK §3.7) is per pole. Across 255 poles, forging takes about 3 years at the same rate [Check: 2³²/(255×10/min) ≈ 3.2 yr]. Still safe for forgery, but state it correctly.
- **Fix:** make the per-pole SOS limit per identifier, not global; add a sub-slot nonce or SOS sequence counter inside the MIC; deduplicate at the server.

**T4. The "cell" is not a collision domain. Major.**
- [Obs] The capacity model (WP §5.3, BK §6.2) treats one gateway's 60 (or 32) poles as an isolated ALOHA domain.
- LoRaWAN has no cells. All 195 poles share the same 8 channels, and a hilltop gateway with the ~8 km reach you indicate (WP §3.2) will hear poles from neighbouring "cells" as interference.
- [Check, my estimate] Your deployed case gives 11.0% loss at G≈0.058 per channel. If all LoRa poles were one collision domain (≈3,800 of the 5,000 bands on LoRa poles), G rises to about 0.35 and **loss to about 50% before capture**.
- Capture and gateway diversity will claw much of this back, but the model includes neither, so the claimed pessimism is **not guaranteed**. The model omits effects in both directions.
- **Fix:** run a sensitivity case with inter-cell interference plus capture (ns-3 `lorawan` module or LoRaSim) and report it.

**T5. The Class A strawman. Major.**
- [Obs] WP §6.1 sums 15 s batch + 90 s confirmation + 60 s downlink + 8 s GATT = 173 s.
- The 15 s and 90 s apply equally to the Class C design (the end-to-end sim flags separation after **105 s**, BK §9.2).
- A Class A pole that uplinks every 15 s has a downlink opportunity within ≤15 s, not 60 s.
- Connectionless broadcast is available to Class A poles too.
- Class B (scheduled ping slots) is never considered.
- The fair difference is roughly "≤15 s vs ~1 s downlink wait", not 173 s.

**T6. SOS latency ignores multi-pole diversity. Major (inconsistency).**
- [Obs] BK §6.1/§9.2: one SOS "was heard by seven poles", and each forwards it.
- BK §7.5 reports a 23% first-attempt loss and 92% within 4 s as if one pole forwards it. With k independent forwarders, first-attempt loss is roughly 0.23^k, at the cost of k× SOS airtime.
- The latency model and the e2e model disagree. Reconcile them; this may *improve* your headline result.

**T7. Address type misuse. Minor–Major.**
- [Obs] WP Eq. 5 and BK §3.4 set both top bits (a *static random* address) but change the address every 15 min.
- The Bluetooth Core spec intends static random addresses to change only at power cycle. A rotating address should be a **non-resolvable private address** (top bits 00).
- Some scanners and stacks cache static addresses.

**T8. τ = 55 s is inconsistent with the corrected spacing. Minor (conservative).**
- [Obs] BK Appendix A: pass_seconds = 55 s "WP-01 Sec. VI-B". At 108 m spacing and 1.25 m/s, the time between poles is ~86 s.
- The 55 s value fits the first draft's 25–100 m spacing. It inflates arrivals by about 1.6× (pessimistic), but it shows that parameters were not re-derived after the spacing correction.

**T9. LoRa MAPL omits the 3 dBi whip. Minor.**
- [Obs] BK §4.3: MAPL = 14 − 0.9 + 5.8 + 126.5 = 145.4 dB, but the text specifies a "3 dBi whip" (WP §3.2). Either include it (148.4 dB) or say it is deliberately dropped as margin.
- "18.4 dB lost, MAPL falls from 145.4 to 124.9" (BK §4.3) is a 20.5 dB drop. The extra 2.1 dB is the 3 dB internal-antenna loss net of the 0.9 dB coax. Say so.

**T10. The propagation model is not a mountain model. Major for range claims.**
- "Free space + one 20 dB ridge" (WP §3.2) is not a valid terrain model. To your credit, you claim no range.
- A paper needs a DEM-based link analysis: SRTM terrain + ITU-R P.526 diffraction or Longley–Rice, from candidate gateway sites.

**T11. The RSSI gates carry most of the localisation and are fragile. Major.**
- The core zone (−75 dBm ≈ 22 m, WP §5.2) and the tether gate (−78 dBm ≈ 30 m, WP §6.2) assume L_body = 14 dB exactly.
- [Check] At 8 dB body loss the −75 dBm gate is ≈41 m; at 16 dB it is ≈18 m. With σ = 4.2 dB, the per-frame distance spread is about ×1.57.
- So "here" varies about 2× with crowd density, and the tether trips frequently at ~25 m [Check: P(weak) ≈ 34% per scan at 25 m].
- None of this is analysed.

**T12. Unsupported claim about the tether. Major.**
- [Obs] BK §9.2: "the tether would have noticed within 20 s". The tether as specified does not work (BK §7.2), and the proposed periodic-advertising fix is neither specified nor simulated. This is an **unsupported** claim.

**T13. The route graph misses transport links. Minor.**
- The model has no ropeway (Bhawan–Bhairon) and no helicopter (Katra–Sanjichhat) edges.
- Algorithm 1 step 4 ("faster than any vehicle") and the 8 m/s suspect speed (BK App. A) would flag every ropeway or helicopter user as a suspected replay.
- [Unverified] that these services operate on the routes you model. Check locally.

**T14. Key extraction is easier than stated. Minor.**
- "Debug port is locked" (WP §4.2). nRF52-series APPROTECT has publicly demonstrated fault-injection bypasses (LimitedResults, 2020) [Unverified details].
- The impact is per-band, which your key derivation already limits. Say so, rather than implying that extraction is prevented.

### 2.6 Methodology. WP 5, BK 6
*Justification:* the model → Monte Carlo → audit pipeline is a strength. But the design choices lack justification, and the baselines are weak.
- [Obs] The baselines in Table 4 are a 2-s raw ping (G = 1060, a strawman) and two designs whose frames exceed 222 B and are therefore **infeasible**. The airtime saving is computed against an infeasible baseline (WP §5.3).
- Missing **strong** baselines:
  - departures piggybacked into the arrival chunk (cost: bytes, not extra frames). This would likely remove most of the "departure lists cost more" effect, which comes from **separate** port-2 frames;
  - ADR/multi-SF;
  - Class B;
  - LoRa TDoA without BLE;
  - GNSS+LoRa badges (which fail under sheds, but are the obvious industry answer);
  - BLE Mesh / PAwR.
- Parameters such as H = 1/3, the 90 s timeout, 15 s/60 s periods, 512 bits/k = 3 and the −75/−65 dBm gates have no stated rationale or sweep.

### 2.7 Experiments and evidence. WP 3, BK 3
*Justification:* there are no measurements. The evidence is self-consistent calculation, and one Monte Carlo checks only its own formula.

| Item | Status |
|---|---|
| Datasets / case studies | **None measured.** The route is schematic (BK Fig 2.2: "not a survey"). The e2e simulation is **n = 1** (one family, BK §9.2), so it is an anecdote. |
| Baselines | Weak or infeasible (2.6) |
| Metrics | Frame loss and G are proxies. Missing: time-to-locate, P(miss person at k consecutive poles) as a function of N (BK §6.4 gives only one point), false-alarm rate per hour for the tether, localisation error in metres. |
| Ablation | Partial: departures on/off, H = 1 vs 3. Missing: Bloom size, chunk size, flush period, gate threshold, number of channels, SF mix. |
| Sensitivity | **Missing**, and this is the biggest gap. Every result hangs on n, L_GI, L_body, σ and the currents, but there is no tornado plot or parameter sweep. |
| Statistics | Monte Carlo results (695,304 frames; SOS latency percentiles) give **no confidence intervals and no run counts**. "Within 1.7 pp" has no spread. Seeds are said to be fixed (BK p.v) but not listed. |
| Error analysis | Good for the first-draft errors (BK Ch.11). Absent for the model's own failure modes. |
| Generalisation | Claimed (Kumbh, tunnels, WP §10) with no analysis. |
| Claims supported? | See 2.16. |

### 2.8 Parameters and numbers. WP 7, BK 7
I recomputed these myself **[Check]**. They are **correct**:
- Coded PHY margin at 50 m = 20.3 dB.
- 98% ranges: 174.0 m / 82.2 m / 4.1 m.
- Gates: −75 dBm ≈ 21.9 m, −65 dBm ≈ 7.5 m, −78 dBm ≈ 30 m.
- FSPL at 8 km and 866 MHz = 109.3 dB; margins +16.1 / −4.4 dB.
- Time on air: 66.82 / 138.50 / 338.18 ms; SF9 SOS = 226.3 ms.
- Single-event G = 42.9% → loss 57.6%; specified 18.2% → 30.5%; no departures 12.0% → 21.3%.
- Airtime cut 57.6% / 72.0%.
- Bloom FPR 1.6% / 8.7% / 57%; capacity 41 @1%, 78 @5%.
- P(Poisson(50) > 55) ≈ 22%.
- Birthday clash ≈ 10%.
- 2⁻³² = 2.33e-10, 2⁻²⁴ = 5.96e-8.
- Tether 0.48%, 98%, 746 µA.
- Coded PHY event = 5.95 ms → 113.2 µA → 12.8 / 9.0 months; 1M PHY 48.2 / 33.8 months.
- RC: τ = 4.2 ms; 895 µF; 29.8 mA.
- EV capture 99.7% / 95.0%.

Your arithmetic is clean. The problems are elsewhere:

| # | Issue | Location | Severity |
|---|---|---|---|
| N1 | **57.6% means two different things:** single-event *loss* (Table 4) and the as-specified *airtime reduction* (WP §5.3, A21). It is a genuine coincidence (I checked), but readers will assume a copy error. Say "coincidentally equal". | WP abstract & §5.3; BK p.iv; A15/A21 | Major (presentation) |
| N2 | The headline surge (3,000 in a **60-pole** cell) is not the deployed configuration (32-pole cells). The abstract headlines a stress case without saying so. | WP abstract | Major |
| N3 | No tolerance rule for "reproduced": 99.4 vs 99.7 (A26), 97.7 vs 97.1 (A12) and 4.2 vs 4.1 (A07) are "reproduced", while 12.2 vs 14.1 (A14) "differs". A26 is matched at n = 150 "the figure closest to the first draft's" (BK §7.4), which **chooses the crowd size to fit**. | BK Ch.11 | Major |
| N4 | A20's "first draft 15.8" is compared against a design variant the first draft never had. A39 is "open" although it is calculated. A41 is "open" although a datasheet lookup settles it now. | BK Ch.11 | Minor |
| N5 | Parent-tag life "about 1.9 months" ignores the tag's own advertising. [Check] 746 µA alone gives ~1.95 months; adding ~113 µA gives ~1.7 months. | WP §6.2, BK §7.2 | Minor |
| N6 | Table 2 / 4.1 columns lack units (Ptx dBm, Roof dB, Srx dBm). G is given "in percent" (an unusual convention; state that G is a dimensionless load ×100). | WP Table 2/4 | Minor |
| N7 | The coin-cell capacity of 620 mAh is the nominal low-drain rating. 14 mA TX pulses and 32 mA buzzer pulses reduce CR2450 usable capacity, more so in the cold. Not modelled. | WP §7, BK §8.1 | Major (battery claim) |
| N8 | "INR 225–235" band cost has no BOM (BK §12.1 admits this). There is no pole, gateway, installation or operating cost at all. | WP §1 | Major (WP) |
| N9 | "8 channels" in IN865 depends on network configuration. Only 3 default channels are mandated (RP002). State that you configure 8. [Unverified that your gateway plan supports 8 in 865–867 MHz.] | WP §5.1 | Minor |
| N10 | Monte Carlo has no CIs or run counts (see 2.7). | WP §5.3, §6.5 | Major |

### 2.9 Reproducibility. WP 8, BK 9
*Justification:* this is unusually strong on paper: a public repo, fixed seeds, a parameter CSV with status labels, generated numbers, a C/Python byte-for-byte cross-check, and 104 tests (BK App. B/C).
- **[Unverified]** I did not clone or run `github.com/0xr4j/rakshasutra`. Every reproducibility score assumes the repo does what BK says.
- Gaps:
  - no archived snapshot DOI (Zenodo) and no commit hash or tag cited in either PDF;
  - no Python version or lockfile mentioned;
  - the cross-references in App. A point to first-draft numbering (I4).

### 2.10 Clarity and writing. WP 7, BK 8
- BK's prose is excellent: plain, precise, honest. WP is dense but readable.
- **WP title (29 words)** is too long, and "without cellular coverage" overstates; the issue is unreliable coverage.
- The WP abstract is long (~250 words) and front-loads caveats. Good honesty, weak hook.
- BK §1.3 starts "The fifth column deserves a word" *before* Table 1.1 and never describes columns 1–4, which looks like cut text. It is also uncited.
- WP: the §4 heading is orphaned at the bottom of p.3, with Table 2 and Fig. 1 between the heading and §4.1.
- BK: blank p.viii, near-empty pp.10, 12, 16, 22. A layout issue, acceptable for a book.
- WP contributions: the split-antenna pole is buried inside the EV bullet (p.2). It deserves its own bullet.

### 2.11 Figures, tables and presentation. WP 7, BK 7
- Figures are clean and honestly labelled ("calculated, not measured"). Good.
- Fig 2 right panel (WP) / 6.1 (BK): the stacked-bar labels overlap ("arrivalsdeparture").
- Fig 3 left / 7.1: the 400–800 ms zero dip is an artefact. BK notes it is a beat; WP does not. Add clock drift to the simulation rather than annotate around it.
- Fig 4 right: the x-axis is log-scale µF with only 10¹–10⁴ ticks. Fine.
- BK Fig 9.1 earns its place. BK Fig 2.2 is good.
- Every figure should show **uncertainty bands**, at minimum shaded σ for the link curves and CIs for the Monte Carlo points.

### 2.12 Limitations and threats to validity. WP 7, BK 8
- BK §12.1 is a genuinely good limitations section. WP has none as a section; its limitations are scattered through it.
- Missed limitations: T1–T4, T11, N7, inter-cell interference, gateway half-duplex during downlinks (Class C tokens and SOS ACKs block uplink reception), the SX1302 demodulator limit under burst load, and band loss/non-return rate.

### 2.13 Ethics, bias and compliance. WP 4, BK 6
- **I1 (Critical, WP):** the DPDP misparaphrase. DPDP Act §9(3) prohibits *tracking or* behavioural monitoring of children. The 2025 DPDP Rules' Fourth Schedule exempts specified classes (educational institutions, crèches/childcare, school/childcare transport) and purposes such as child safety. Secondary commentary is consistent on this, but I did not read the gazette text [Unverified exact wording]. **A shrine board is not obviously in an exempt class.** BK correctly defers to counsel; WP does not. Fix WP §8 and cite the Rules.
- No mention of **ethics-committee approval** for any future pilot with minors (ICMR guidelines for research involving children apply in India).
- **Function creep:** a central server holding all keys in a security-sensitive region. You need independent oversight, audit logs reviewed by a third party, and a statement on law-enforcement access. BK Ch.10 touches on this ("Whoever holds the master key…"); WP does not.
- **E-waste:** welded-shut lithium coin-cell bands retired every 9–12 months at this scale. Not discussed.
- **Cultural sensitivity:** naming a tracking device after a sacred thread may be welcomed or resented. Consider at least acknowledging that the name was chosen deliberately and checking it with stakeholders.
- No conflict-of-interest or funding statement in either document (needed by every journal).

### 2.14 Citations and formatting. WP 4, BK 3
- See 2.4: two miscitations, two uncited references, misattributed sensitivity, and BK has no inline citations.
- The standards cited are old: Bluetooth Core 5.1 (2019). Coded PHY dates from 5.0; cite the current core version you design against.
- [8] WPC has no notification number or date.
- [7] DPDP should be paired with the DPDP Rules 2025.
- Uncited facts: footfall, the RFID Yatra Parchi, the phone ban, GI shelter dimensions (3.2 × 4.5 m), the EV speed of 20 km/h, and route lengths.

### 2.15 Practical / industry value. WP 4, BK 4
- **Deployment feasibility:** no installation plan (power on existing light poles? which ones?), no IP rating, no lightning or ESD protection, no maintenance plan.
- **Cost:** only the band estimate. No CAPEX/OPEX table (255 poles, 6 gateways, server, staff, band losses).
- **Operations:** issuance and return logistics at Katra, alternative exits (ropeway/helicopter), sanitisation throughput, SOP for responders, false-alarm handling load per hour.
- **Scalability:** Table 4 is the only scalability evidence, and it has the T4 caveat.
- **Risk register:** missing (regulatory, privacy breach, misuse, battery ingestion, liability if the system fails to find a child).

### 2.16 Claims check

| # | Claim (location) | Verdict |
|---|---|---|
| C1 | No frame exceeds 222 B "however dense the crowd" (WP abstract) | **Supported** by construction (chunking + fixed Bloom) |
| C2 | 30.5% / 21.3% vs 57.6% loss at 3,000 (WP abstract) | **Partially**: correct under an isolated-cell pure-ALOHA model; the deployed layout differs (N2); inter-cell interference is ignored (T4) |
| C3 | Airtime cut 57.6–72.1% (WP §5.3) | **Partially**: measured against an infeasible baseline (2.6) |
| C4 | Unlinkability against A1 except within a slot (WP §4.5) | **Unsupported / likely false** (T1) |
| C5 | Unforgeable alarms against A2/A3 (WP §4.5) | **Partially**: forgery yes; replay and DoS no (T3) |
| C6 | Poles hold no secret that identifies anyone (BK Ch.2) | **Supported** |
| C7 | SOS median 0.5 s; 92% within 4 s (WP §6.5) | **Partially**: no CIs; ignores multi-pole diversity (T6) |
| C8 | Passengers at 20 km/h captured, 99.7% / 95% (WP §6.4) | **Partially**: a primary-channel-only collision model; aux-channel following ignored (acknowledged in BK §7.4) |
| C9 | Battery 9.0–12.8 months (WP §7) | **Partially**: nominal capacity, currents for an unchosen chip (N7, A41) |
| C10 | Split antenna works under steel roofs (WP Table 1) | **Unsupported**: roof losses are design values (acknowledged) |
| C11 | Class C wake token 2.5–5 s (WP §6.3) | **Unsupported** (acknowledged) |
| C12 | Tether alerts at 30 m with a −78 dBm gate (WP §6.2) | **Unsupported**: no false-alarm analysis (T11) |
| C13 | "Tether would have noticed within 20 s" (BK §9.2) | **Unsupported** (T12) |
| C14 | "Every result is reproduced by open code" (WP abstract) | **Plausible, unverified by me** |
| C15 | Compliant with the DPDP Act (WP §8) | **Unsupported, and the law is misstated** (I1) |
| C16 | 98% delivery out to 174 m (WP §3.2) | **Supported as a calculation**, conditional on unmeasured n, L_body, σ |

**Overclaiming flags:** C4 and C15 in WP are the serious ones. BK is generally well calibrated, apart from C13.

---

## PART 3: Missing, wrong, and what to do

### 3.1 White paper (WP)

**MISSING (in priority order)**
1. A sensitivity analysis over n, L_body, L_GI, σ, τ and the currents (a tornado plot plus 2–3 sweeps).
2. A related-work section with GAEN/DP-3T, Becker 2019, LoRa scalability literature, Class B, Amazon Sidewalk, LoRa TDoA, GNSS+LoRa, and Hajj/NDMA crowd management.
3. An operational metric: time-to-locate and P(person unseen > X min) against N.
4. Derivation of N (concurrent bands) from footfall, dwell time and uptake.
5. Inter-cell interference plus a capture-effect capacity case.
6. A cost table (CAPEX/OPEX) and deployment/maintenance plan, plus a risk register.
7. A not-endorsed disclaimer, a funding/COI statement, and a pilot ethics plan.
8. Confidence intervals and run counts for every Monte Carlo number.
9. Archived code DOI and commit hash.

**ISSUES**
- **Critical:** I1 (DPDP misstatement); T1 (counter linkability vs. the unlinkability claim); T2 (tether-lost flag in clear).
- **Major:** T3, T4, T5, T6, T10, T11, N1, N2, N7, N8; the miscitations [9]/[11]; I2 (three vs six fixes); I3; no sensitivity analysis; strawman baselines.
- **Minor:** T7, T8, T9, N5, N6, N9; uncited [10]/[13]; the orphan §4 heading; the long title.

**FIXES** (step by step, with effort and expected gain)

| # | Action | Effort | Improvement |
|---|---|---|---|
| 1 | Rewrite §8: quote §9(3) correctly, cite the DPDP Rules 2025, state that the exemption question is open, add the disclaimer and COI | Low | Removes the critical legal/credibility risk |
| 2 | Protocol rev 3: drop/mask the counter, NRPA address type, encrypt F_stat except SOS, separate wake-token ID, per-ID SOS limit plus SOS nonce. Rerun the tests. | Medium | Turns two critical privacy findings into a contribution |
| 3 | Add a linkability experiment: simulate A1 with receivers at k poles and report linking success before and after the fix | Medium | Gives the privacy claim evidence instead of assertion |
| 4 | Capacity: add capture (e.g. a 6 dB co-channel rejection rule), inter-cell interference and multi-gateway diversity; add piggybacked departures as a baseline; drop or flag infeasible baselines | Medium | Makes Table 4 defensible |
| 5 | Sensitivity analysis plus CIs for all Monte Carlo results | Low–Med | Answers the "nothing is measured" objection as far as a model can |
| 6 | Related-work rewrite (≥25 references, critiqued, with a comparison table) | Medium | Lit score 2 → 7 |
| 7 | One afternoon of bench measurement under any GI shed (the BK §4 box): L_GI at 2.4 GHz and 868 MHz, n, a Coded PHY RSSI vs distance curve | Medium | Moves Evidence from 3 to 6. Changes the paper's category. |
| 8 | Fix N1/N2/I2 wording; add units; split the contributions | Low | Clarity |
| 9 | Cost/deployment/risk appendix | Medium | Practical value 4 → 7 |

**Suggested WP title**
> *Rakshasutra: Locating Separated Pilgrims Under Steel Shelters with Pseudonymous BLE Wristbands and Airtime-Bounded LoRaWAN Relays*

**Suggested WP abstract (≈190 words)**
> Pilgrims separated on covered mountain routes are hard to find: cellular service is congested or blocked, phones are banned near the shrine, and gate RFID sees no one between gates. We present Rakshasutra, a design in which coin-cell BLE wristbands broadcast short, keyed pseudonyms and pole-mounted relays under the shelter roof forward compact, airtime-bounded summaries over LoRaWAN (IN865). Its three design elements are (i) a 15-byte authenticated advertisement whose identifier and address rotate every 15 minutes, (ii) an edge filter that reports each arrival once and summarises presence as a fixed 64-byte Bloom digest, so that no uplink exceeds the payload limit at any density, and (iii) a split-antenna pole that keeps both radios on the unobstructed side of the roof. Using an open, test-pinned model of a 22.5 km, 255-pole route, we estimate [X]% uplink loss for [deployed N] wearables and [Y]% under a [defined] surge, a median SOS latency of 0.5 s, and 9–13 months of battery life on Coded PHY. We report a sensitivity analysis over the unmeasured propagation parameters, identify six mechanisms of an earlier draft that fail and their fixes, and release all code. No hardware has yet been measured.

**Suggested contribution statements**
1. An airtime-bounded pole policy (report-once arrivals + fixed-size digest), with a closed-form ALOHA model checked by Monte Carlo and compared against feasible baselines.
2. A split-antenna pole for steel-roofed corridors, with a link budget and sensitivity bounds.
3. A pseudonymous, authenticated BLE frame adapted from the rotating-identifier designs of exposure notification, with an explicit linkability analysis.
4. An open, executable audit methodology that regenerates every number in the paper from code.

### 3.2 Book (BK, treated as the "journal paper")

**MISSING**
1. Inline citations throughout. As written, this is disqualifying for any journal.
2. Everything in WP MISSING items 1–5 and 8–9.
3. A formal problem statement and evaluation metrics chapter.
4. A related-work chapter (BK §1.3 is a half page).
5. Multiple-run e2e simulations (n ≥ 1,000 families), not n = 1.
6. An explicit "reproduced" tolerance rule in Ch.11.

**ISSUES**
- **Critical:** T1, T2 (shared with WP); no inline citations (if submitted as a paper).
- **Major:** T3, T4, T5, T6, T11, T12; I4 (App. A references); N1, N3, N7; length and genre (a 43-page monograph is not a journal article).
- **Minor:** I6, N4, N5; §1.3 dangling text; blank pages.

**FIXES**

| # | Action | Effort | Improvement |
|---|---|---|---|
| 1 | Decide the genre. Keep BK as a **technical report** (Zenodo DOI, version 1.1) and **write a separate 12–14-page journal manuscript** from WP rev 3 + BK derivations + new evidence. | — | Prevents a desk reject |
| 2 | Add inline citations to BK and fix the App. A cross-references to rev-2 numbering | Low | Credibility |
| 3 | Add a tolerance rule to Ch.11 (e.g. reproduced if within 2% relative or within the rounding of the stated digits). Re-label A26/A39/A41. Remove the n = 150 choice. | Low | Audit integrity, which is your selling point |
| 4 | Remove or qualify the C13 "20 s" claim | Low | Calibration |
| 5 | Run the e2e simulation as a Monte Carlo study (vary branch, N, drop rate, walking speeds) and report time-to-flag distributions | Medium | Real evidence for the alert pipeline |
| 6 | All WP fixes 2–7 | — | — |

---

## PART 4: Simulated peer review

### 4.1 Journal review of BK ("A Thread Through the Crowd")

**Recommendation: Reject in current form (encourage resubmission as a new manuscript).** If the same content were cut to journal format with citations, I would recommend **major revision** at IEEE Access or Sensors, and **reject** at IoT-J, Ad Hoc Networks or EWSN without measurements.

**Summary.** The manuscript proposes a BLE-wristband / LoRaWAN-pole architecture for locating separated pilgrims, and supports it with analytic models, Monte Carlo checks and a reproducibility audit of an earlier draft. No hardware results are presented.

**Strengths**
1. An unusually honest evidence policy: every number is labelled calculated or simulated, and errors in the earlier draft are documented (Ch.11).
2. Careful, correct arithmetic. The reviewer re-derived the link budget, time on air, ALOHA loss, Bloom FPR, Coded PHY timing, battery life and RC droop, and all match.
3. Good engineering insights: departure lists cost more than they save (§6.4); the capacitor time-constant argument (§8.3); the Coded PHY battery penalty (§8.2); the accelerometer failure for vehicle passengers (§7.4).
4. Reproducibility infrastructure (App. B/C) exceeds the norm in this field.
5. A socially significant, under-served application.

**Weaknesses**
1. No empirical validation. Every range, lifetime and localisation result depends on unmeasured parameters, and no sensitivity analysis is given.
2. The privacy claims are undermined by cleartext fields (counter, tether-lost flag, battery, role bit) and rotation timing. The tether-lost flag is a safety hazard.
3. The capacity model assumes isolated cells and ignores capture and inter-cell interference, so its direction of bias is unknown.
4. Baselines are strawmen or infeasible. Class B, piggybacked departures, TDoA and GNSS+LoRa are absent.
5. Related work and citations are inadequate; there are no inline citations.
6. The end-to-end evaluation is a single run.
7. The format is a book, not an article.

**Questions to the authors**
1. What is the expected concurrent number of bands, derived from footfall and uptake?
2. How does loss change when neighbouring cells interfere and capture is modelled?
3. What fraction of bands can a passive adversary with receivers at 5 poles link across slots?
4. Why are departures sent as separate frames instead of inside arrival chunks?
5. What is the tether's false-alarm rate per hour at 10, 20 and 30 m separation under σ = 4.2 dB?
6. How do multiple poles forwarding the same SOS affect latency and load?
7. Why a static random address type for a rotating address?
8. What is the tolerance used to declare a claim "reproduced"?

**The 5 hardest questions, and how to answer them**

1. **"Nothing is measured. Why is this a paper and not a proposal?"**
   *Answer:* do not argue; change the facts. Add the one-afternoon GI-shed measurement (L_GI at both bands, n, a Coded PHY RSSI curve). Present the models as *validated at the link level, projected at the system level*, and add a sensitivity analysis that shows which conclusions survive across the plausible parameter range (e.g. "frames stay legal at any N" survives everything; "174 m range" does not).

2. **"Your rotating pseudonym is linkable through the cleartext counter. Isn't the privacy contribution void?"**
   *Answer:* concede it, then show the fix and the evidence. Remove or mask the counter (the server already tracks ĉ±1), align rotations to an epoch, encrypt the status flags, use NRPA addresses. Report a linking-attack simulation before and after the fix. This turns your biggest weakness into a contribution.

3. **"Your LoRa 'cell' isn't isolated, and you ignore capture. Is the claimed pessimism real?"**
   *Answer:* rerun with inter-cell interference *and* capture plus multi-gateway reception, ideally in ns-3's `lorawan` module or LoRaSim as an independent simulator. Report both directions. If loss rises, add SF diversity or more channels and show that the design still meets an *operational* target.

4. **"Your baselines are strawmen. Would a well-designed standard LoRaWAN solution do as well?"**
   *Answer:* add (a) 15 s batching with departures piggybacked, (b) Class B for alerts, and (c) a GNSS+LoRa badge evaluated qualitatively under sheds. Concede where they tie. Your unique claims then narrow to: bounded frames at any density, the roof-split pole, and a no-phone alert path.

5. **"What does 21% frame loss mean for a lost child?"**
   *Answer:* translate it into the operational metric. P(person unseen at k consecutive poles) = loss^k (BK §6.4 already has 1-in-9 for k = 2). Then give the time-to-flag distribution from a Monte Carlo of the e2e scenario (n ≥ 1,000), and the time-to-locate for SOS, tether and server-detected separation separately.

### 4.2 Technical decision-maker's review of WP (shrine operator / integrator / CTO)

**Verdict: interesting concept, not decision-ready.** Fund a **bench study and a 10-band / 3-pole prototype**, not a deployment.

- **What I like:** no dependence on phones or carriers; reuses existing poles; per-band cost is plausibly low; the author is transparent about what is unproven; open source lowers vendor lock-in.
- **What stops me:**
  1. No cost of ownership: poles, gateways, server, staff, band attrition, battery retirement.
  2. No operating procedure: who responds, how fast, and what happens on a false alarm.
  3. The legal position on tracking children under DPDP is misstated.
  4. The safety leak (the tether-lost flag readable by any phone) would be a reputational disaster if found after launch.
  5. No field data on the one thing I cannot model myself: whether it works under our sheds in a real crowd.
  6. No integration story with our existing RFID, CCTV and lost-and-found.
- **What I'd need next:** a 2-page cost model, the bench measurement, a legal opinion, a privacy fix, and a pilot proposal with success criteria, for example "median time-to-locate under 5 min for N test volunteers".

---

## PART 5: Where to publish

**Verification status.** I ran web searches on 23–24 Nov 2026. Anything not confirmed is marked [Unverified]. Acceptance rates and review times are **not** published consistently, so all such figures below are my rough expectations, labelled **est.**

### 5.1 The journal manuscript (built from WP rev 3 + BK derivations)

Ranked from best fit (ambitious) to safest fallback:

| Rank | Venue | Type | Scope match | Indexing | IF / tier | Accept. / review time | Cost | Next deadline / cycle | Format | Fit / why not |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 (ambitious) | **IEEE Internet of Things Journal** | Journal | LPWAN systems, BLE, privacy-preserving IoT: strong | SCIE, Scopus, IEEE Xplore | 2024 JIF 8.9 (Q1) per a Southampton JCR table; 2025 value [Unverified] | est. low (~15–25%); est. 3–6 months to first decision [Unverified] | Hybrid: free on the subscription route; OA optional [Unverified amount] | Rolling | ~12–14 double-column pages [Unverified current limit] | **Only with measurements** plus the privacy fix plus strong baselines. Without them: reject. |
| 2 (ambitious) | **EWSN** (Int'l Conf. on Embedded Wireless Systems and Networks) | Conference | Embedded wireless, LoRa/BLE: strong | ACM DL / proceedings [Unverified for 2027] | Respected specialist venue | est. ~25–35% [Unverified] | Registration only | **2027 call not found.** EWSN 2026 had deadlines on 4 Feb and 1 May 2026 with a one-shot revision. Expect a similar cycle for 2027 [Unverified]. | 2026: full 12 pp, short 6 pp | Needs a hardware prototype. A **short paper** with bench data is realistic. |
| 3 (realistic) | **Elsevier *Internet of Things*** | Journal | Applied IoT systems | Scopus; JCR-listed per aggregators [Unverified] | Aggregators disagree: 7.6 vs 10.8 for 2025 [Unverified] | est. 25–35%; 2–4 months [Unverified] | Hybrid (free subscription route) [Unverified APC] | Rolling | Elsevier template, no strict limit [Unverified] | Good fit after a bench study plus sensitivity analysis |
| 4 (realistic) | **Elsevier *Ad Hoc Networks*** | Journal | LPWAN MAC/capacity analysis | SCIE, Scopus | Aggregators: 4.4–7.3 for 2025 (conflicting) [Unverified] | est. 20–30% [Unverified] | Hybrid [Unverified] | Rolling | — | Fits if you lead with the capacity model plus validation |
| 5 (realistic, societal) | **ACM COMPASS** (Computing and Sustainable Societies) | Conference | ICT for societal problems in the Global South: **very strong thematic fit** | ACM DL | Well regarded ICTD venue | est. ~25–35% [Unverified] | Registration | **2027 call not found.** COMPASS 2026 had a second-round deadline of 15 May 2026 (extended); conference 27–31 Jul 2026. Expect spring 2027 [Unverified]. | ACM format [Unverified length] | Values stakeholder engagement: a letter or meeting with the shrine operators would strengthen it a lot. Design-only may be accepted as a short or "notes" paper. |
| 6 (safe) | **IEEE Access** | Journal (OA mega) | Broad | SCIE, Scopus, IEEE Xplore | Mid-tier | est. ~25–30%; fast (est. 4–8 weeks) [Unverified] | APC conflicting: **$2,075** (IEEE OA page), **$2,800** (a 2026 society listing) [Unverified for your submission date]. Low-income-country discounts exist; India's eligibility [Unverified]. | Rolling | No page limit (<20 pp recommended) | Accepts design + simulation if rigorous. Will want the sensitivity analysis and related work. |
| 7 (safe) | **MDPI *Sensors*** | Journal (OA) | Sensor networks, BLE, LoRa | SCIE, Scopus | MDPI pages show 3.5 (2024); a third-party source says 4.0 for 2025 [Unverified] | est. higher; fast (weeks) [Unverified] | **CHF 2,600** per a 2026 MDPI page [Unverified as the standard rate] | Rolling; many special issues | No strict limit | Fast and likely, but lower prestige. Scrutinise any special-issue guest editor. |
| 8 (safe, regional) | **COMSNETS** (Bengaluru), main track or a workshop | Conference | Networking, India-centric: good | IEEE Xplore | Strong regional | est. ~20–30% main [Unverified] | Registration | **COMSNETS 2027 main deadline was 31 Aug 2026 (passed);** posters closed 12 Nov 2026; the 2027 workshop deadline is listed as TBA. Next main deadline: ~Aug 2027 (COMSNETS 2028) [inferred]. | ~ IEEE double-column [Unverified] | A poster or workshop is a good first public appearance. |
| alt. | **IEEE GHTC** (Global Humanitarian Technology Conf.) | Conference | Humanitarian tech: strong theme | IEEE Xplore (full papers indexed) | Applied | est. moderate | Registration | **2027 call not found.** GHTC 2026: full papers due 29 Apr 2026, 4–8 pp. Expect ~Apr 2027 [inferred]. | 4–8 pp | Safe and on-theme, but low prestige for a systems CV. |
| split option | **ACM WiSec** | Conference | Wireless security/privacy | ACM DL | Top specialist | est. low | Registration | **2027 call not found.** WiSec runs two submission rounds a year (2026 at CISPA, 30 Jun–3 Jul) | — | Only if you split out the **privacy protocol** after fixing T1–T3 and formally analysing linkability. Not with the current frame. |

**Not recommended:** IEEE Internet of Things Magazine. Its guidelines say research projects, experiments and prototypes are not appropriate subjects; it wants articles about **actual deployments**. Revisit after a pilot.

### 5.2 The white paper / book: industry channels

| Channel | What to do | Status |
|---|---|---|
| **TechRxiv** | Post WP rev 3 as a preprint. Free, moderated, no peer review, usually live within ~4 business days, CC licence of your choice. IEEE venues generally accept preprints (confirm per venue). | Verified (general policy) |
| **arXiv** (cs.NI, cross-list cs.CR) | Since 21 Jan 2026 a new author needs a personal endorsement from an established author in the category, or prior authorship plus an institutional email. As an independent researcher you will probably **need an endorser in cs.NI**. | Verified (blog); cs.NI specifics [Unverified] |
| **Zenodo** | Archive BK v1.x plus a tagged release of the repo with a DOI. Cite the DOI in every paper. | Standard practice |
| **SSRN** | Poor fit for an engineering design. Skip. | Opinion |
| **embedded world Conference** (Nuremberg) | 2027 runs 16–18 Mar 2027, but the abstract deadline was **28 Sep 2026 (passed)**. Target 2028 (expect ~Sep 2027). Bluetooth SIG runs its own session call there. | Verified |
| **IEEE Public Safety Technology Initiative**: call for white papers | A flyer dated Nov 2025 exists; the current status is [Unverified]. A natural home for the WP as a white paper. | Partly verified |
| **Trade press** | *Electronics For You* (India), EE Times / EE Times India, Hackster.io write-up of the bench study | [Unverified submission routes] |
| **Standards / community** | LoRa Alliance member stories (need membership), The Things Network forum, Bluetooth SIG blog/events | [Unverified] |
| **Stakeholders** | A short, non-technical brief to the shrine operator and the J&K disaster-management authority; NDMA crowd-management contacts | Opinion: this matters more than any venue |

**Should WP become a paper?** Yes. WP rev 3 plus bench data is the paper. BK stays as the citable long-form companion (technical report). Do **not** submit BK itself anywhere peer-reviewed.

### 5.3 Predatory or low-quality venues to avoid
- **WASET** (World Academy of Science, Engineering and Technology) conferences, which are widely documented as predatory.
- "International Journal of …" titles that promise review in days with a fee per page, for example IJERT, IJSER, IJRASET, IJIRCCE-type outlets. Check each against Scopus, the DOAJ and Think.Check.Submit before trusting it.
- **Hijacked journal sites:** always reach the journal through the publisher's domain, not a search ad.
- **Conferences claiming "Scopus/IEEE indexing":** confirm the conference record number on IEEE's conference search and that past proceedings are actually in Xplore. Some Indian IEEE-sponsored conferences have had mass retractions in recent years [general knowledge; check specific venues].
- **MDPI special issues:** not predatory, but quality varies by guest editor. Check the editor's record and the special issue's acceptance pattern.

### 5.4 Recommended submission strategy
1. **Now (weeks 1–2):** fix the critical items (DPDP text, privacy fields, disclaimers). Post **WP rev 3 to TechRxiv** and archive BK plus the code on **Zenodo**. This timestamps your work. Preprinting is compatible with most IEEE and Elsevier journals, but confirm per venue.
2. **Weeks 2–4:** run the bench measurement under one GI shed and the sensitivity, capture and linkability studies.
3. **First target:** **IEEE Access** if you want a quick, solid publication, or **Elsevier *Internet of Things*** if you can wait. If you get a prototype working by early 2027, aim for an **EWSN 2027 short paper** (watch for the call; the 2026 pattern suggests Feb/May deadlines).
4. **In parallel:** a COMSNETS 2027 workshop paper if a workshop call opens, or the **COMPASS 2027** spring deadline with stakeholder input.
5. **If rejected:** IEEE Access → MDPI *Sensors*; Elsevier IoT → *Ad Hoc Networks* → IEEE Access.
6. **Split later:** once the protocol is fixed and analysed, a separate privacy paper (WiSec, or a PETS-style venue if you do a formal analysis). Keep the system paper focused on capacity, the pole and the alert pipeline.
7. **Field pilot → IEEE IoT Journal / IoT Magazine.** Real deployment data is what unlocks the top venues.

---

## PART 6: Final scorecard

| Criterion | Weight | WP | BK |
|---|---|---|---|
| 1 Novelty | 10 | 5 | 5 |
| 2 Significance | 8 | 6 | 6 |
| 3 Problem definition | 5 | 7 | 8 |
| 4 Literature & positioning | 8 | 2 | 2 |
| 5 Technical soundness | 12 | 5 | 6 |
| 6 Methodology | 8 | 5 | 6 |
| 7 Experiments & evidence | 12 | 3 | 3 |
| 8 Parameters & numbers | 6 | 7 | 7 |
| 9 Reproducibility | 6 | 8 | 9 |
| 10 Clarity & writing | 5 | 7 | 8 |
| 11 Figures & tables | 3 | 7 | 7 |
| 12 Limitations | 4 | 7 | 8 |
| 13 Ethics & compliance | 5 | 4 | 6 |
| 14 Citations & formatting | 3 | 4 | 3 |
| 15 Practical / industry value | 3 | 4 | 4 |
| 16 Claim calibration | 2 | 6 | 7 |
| **Weighted total /100** | 100 | **51.5** | **56.4** |

(Weights are my opinion for a systems/IoT journal: soundness and evidence weigh most.)

**Readiness verdicts**
- **WP:** *Needs major work.* Fine as a public white paper once the critical items are fixed (this week). For peer review, it needs evidence.
- **BK:** As a self-published technical report, *needs minor work* (citations, App. A references, tolerance rule, the C13 claim). **As a journal paper, it needs rethinking:** wrong genre, no citations, no measurements.

**Top 5 changes that would raise quality the most**
1. **Bench measurement under one GI shed** (L_GI at both bands, path-loss exponent, Coded PHY RSSI vs distance, with and without bodies). This changes the paper's category.
2. **Fix and *evaluate* the privacy design:** remove the counter, encrypt the flags, use NRPA addresses, add an SOS nonce and per-ID limit. Run a linking-attack simulation.
3. **Sensitivity analysis plus CIs** on every result, and an **operational metric** (time-to-locate, P(unseen for k poles)).
4. **A capacity model with capture, inter-cell interference and feasible, strong baselines** (piggybacked departures, Class B).
5. **A real related-work section** (≥25 references) with the two miscitations fixed and the DPDP text corrected.

**Estimated acceptance probability for the top 3 practical venues** [Opinion; rough]

| Venue | As is (WP-based) | After fixes 2–5, no hardware | After fixes 1–5 (bench data) | Reasoning |
|---|---|---|---|---|
| IEEE Access | 15–25% | 40–55% | 60–70% | Accepts design + simulation if rigorous. Reviewers will hit related work and baselines first. |
| Elsevier *Internet of Things* | 5–10% | 20–30% | 40–50% | Expects some real-world validation and stronger positioning. |
| EWSN 2027 (short paper) | ≈0% (no hardware) | 5–10% | 25–35% | A hardware-centric venue. The bench study plus pole prototype is the entry ticket. |

### Revision roadmap (4 weeks; compress to 2 by skipping week 4)

| Week | Work | Output |
|---|---|---|
| **1** | Fix DPDP §8, disclaimers and COI; protocol rev 3 (counter, flags, NRPA, SOS nonce/limit) with tests; fix the miscitations and App. A references; add the tolerance rule; remove C13; fix N1/N2/I2 wording | WP rev 3 draft; BK v1.1; tagged repo |
| **2** | Bench measurement under a GI shed (2 BLE dev boards, an SX1262 pair, tape measure; repeat with people standing between). Log raw data to the repo. | Measured L_GI, n, σ; first "[measured]" label |
| **3** | Sensitivity/tornado analysis; capture plus inter-cell capacity runs; piggybacked-departure and Class B baselines; linkability simulation; Monte Carlo CIs; e2e Monte Carlo with n ≥ 1,000 | New Table 4, Fig. 2, a privacy figure, a sensitivity figure |
| **4** | Related-work rewrite (≥25 references); write a 12–14 pp journal manuscript in the target template; cost/deployment appendix; post the preprint (TechRxiv) and Zenodo DOI; submit to venue 1 | Submitted manuscript plus preprint |

---

### Sources consulted for Part 5
- [COMSNETS call for papers](https://comsnets.org/call_for_papers) · [COMSNETS CFP PDF](https://www.comsnets.org/assets/CALL%20FOR%20PAPERS%20COMSNETS.pdf) · [COMSNETS 2027 workshops](https://www.comsnets.org/workshops.php)
- [ACM COMPASS 2026 deadlines](https://compass.acm.org/?p=12327)
- [EWSN 2026 call for papers](https://ewsn26.netd.cs.tu-dresden.de/calls/papers)
- [ACM WiSec 2026 call for papers](https://wisec26.events.cispa.de/call-for-papers/)
- [IEEE Access APC page](https://ieeeaccess.ieee.org/about/article-processing-charges/) · [IEEE OA APC page](https://open.ieee.org/for-authors/article-processing-charges/) · [IEEE 2026 APC list](https://journals.ieeeauthorcenter.ieee.org/wp-content/uploads/sites/7/2026-07-30-IEEE-Article-Processing-Charges-List.pdf)
- [MDPI Sensors](https://www.mdpi.com/journal/sensors) · [Sensors 2026 SI page (APC)](https://mdpi.com/journal/sensors/events/6993)
- [IEEE IoT Magazine open call](https://comsoc.org/publications/magazines/ieee-internet-things-magazine/cfp/open-calls) · [IoT Magazine submission guidelines](https://comsoc.org/publications/magazines/ieee-internet-things-magazine/paper-submission-guidelines)
- [Southampton JCR 2025 table (IoT-J)](https://generic.wordpress.soton.ac.uk/sxn/2025/06) · [IEEE citation rankings 2025](https://innovate.ieee.org/ieee-journals-continue-to-excel-in-citation-rankings-2025/)
- [Ad Hoc Networks metrics (aggregator)](https://www.journalmetrics.org/journal/ad-hoc-networks) · [Internet of Things metrics (aggregator)](https://www.journalmetrics.org/journal/internet-of-things)
- [arXiv blog 2026](https://blog.arxiv.org/2026) · [arXiv endorsement help](https://info.arxiv.org/help/endorsement.html)
- [TechRxiv submission guidelines](https://techrxiv.figshare.com/f/submission-guidelines) · [TechRxiv FAQ](https://techrxiv.figshare.com/f/faqs)
- [embedded world 2027 CfP](https://events.componeers.net/embedded-world-conference/call-for-papers) · [elektroniknet note](https://www.elektroniknet.de/international/25th-embedded-world-conference-call-for-papers-has-started.4f8eb910-ce96-4a8f-9403-4f6729a9c506.html)
- [IEEE GHTC 2026 (Region 6)](https://ieee-region6.org/?p=58397) · [IEEE PSTI white-paper call flyer](https://publicsafety.ieee.org/wp-content/uploads/2025/11/PSTI-Call-for-Whitepapers-Flyer.pdf)
- [DPDP Fourth Schedule (dpdpa.com)](https://www.dpdpa.com/schedule/schedule4.html) · [DSCI FAQ on children's data](https://www.dsci.in/files/content/documents/2025/FAQs-on-Children-and-PwD-personal-data.pdf) · [Storyboard18 on DPDP exemptions](https://www.storyboard18.com/digital/dpdp-rules-carve-out-key-exemptions-for-healthcare-providers-schools-and-childcare-services-processing-childrens-data-84208.htm)
