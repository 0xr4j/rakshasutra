# Third review: code, white paper and book, line by line

> **What this document is.** An AI-assisted review (Claude, by Anthropic) written as a senior referee at a top
> venue would write it, at the author's request on 28 November 2026. It is **not** a journal peer review. It
> covers commit `7c1d6d0`: the Python package, the C pole core and sketch, the experiments, WP-01 revision 3
> and the book. Every finding marked **confirmed** was reproduced by running the repository's own code; the
> probes are described inline so that anyone can rerun them.
>
> **Status:** every finding has been fixed or corrected; see [RESPONSE.md](RESPONSE.md#third-review).

## Verdict

The engineering is careful and the arithmetic, where I checked it, is right: AES and CMAC match the RFC
vectors, the C core and Python agree byte for byte, the time-on-air, link-budget, Bloom, battery and droop
formulas are correct, and every bibliography entry I checked is real and correctly cited. The repository's
reproducibility is better than most published work.

But this pass found **three code defects that break stated behaviour** and **several claims that the code or
the physics does not support**. Two of them matter beyond bug-fixing:

1. Anyone can **block a real SOS** at a pole for 90 s by first broadcasting a forged SOS that copies the band's
   public pseudonym. This contradicts the paper's claim that "a band standing near the pole still gets through".
2. The choice of Coded PHY rests on comparing range with the **full** pole spacing, a criterion the paper never
   states. Against the half spacing that an SOS actually needs, 1M PHY covers the design case and gives four
   times the battery life. The earlier reviews, including mine, made the same mistake. The central
   radio trade-off should be re-argued.

Not ready for a top venue. Fix the confirmed defects and correct the claims below before any submission. None of
the fixes is large.

## Summary

| ID | Severity | Where | Finding |
|---|---|---|---|
| C1 | Critical | `edge.py:80`, `rs_core.c:245`, WP l.293–295 | A forged SOS that copies a heard pseudonym blocks the real SOS at that pole for 90 s (confirmed) |
| C2 | Critical | `server.py:148`, `protocol.py:237` | 48.7% of wake tokens are rejected by the band they target (confirmed) |
| C3 | Critical | `server.py:146` | The separation check crashes when a family member has never been located (confirmed) |
| M1 | Major | WP l.303, book §3.7, §6.6 | "Carrying the MIC in arrival reports would close [replay]": it would not |
| M2 | Major | `resolver.py:133` | Tuple status bits can be flipped on air without the key (confirmed) |
| M3 | Major | WP §3.2, book §4.2, §4.5, §12.1 | Range is compared with the full pole spacing; the criterion is unstated, and it decides Coded vs 1M PHY |
| M4 | Major | `simulate.py:173`, WP l.444–446 | SOS copies from several poles are simultaneous, not independent; nothing handles their acknowledgements |
| M5 | Major | WP l.43, l.462–469, book §9.3 | Even with the 30 s confirmation, residual false separations still swamp the control room by the paper's own argument; the abstract quotes the unconfirmed delay |
| M6 | Major | `kinematics.py:31`, WP l.428–433 | Coded PHY extended-advertising scanner load is ignored; EV capture in a crowd is overstated |
| M7 | Major | `capture.py`, WP l.381–388 | The capture model has no timing condition, so "bracketed between 5.2% and 17.4%" is not a bracket |
| M8 | Major | `rakshasutra_pole.ino:55–60, 124` | An SOS waits behind queued uplinks and receive windows; "leaves here within 10 ms" is wrong |
| M9 | Major | WP §1, book Ch. 1 | Empirical claims about the site have no source |
| m1–m16 | Minor | various | See the list at the end |

---

## Critical

### C1. A forged SOS blocks a real one (confirmed)

**Where.** `src/rakshasutra/edge.py:74-84`; `firmware/rakshasutra_pole/rs_core.c:237-251` (`sos_allowed`); claim
at WP l.293–295 and book §6.1 step 2.

**What happens.** A pole holds no key, so it forwards any frame whose header has the SOS bit set, at most once
per *pseudonym* per 90 s. The Rolling_ID is broadcast in clear 1.25 times a second, so an attacker who copies it
can send a forged frame (SOS bit set, any MIC) and get it forwarded under that pseudonym first. The genuine SOS,
which carries the same pseudonym, is then suppressed at that pole for 90 s. The server correctly drops the forgery
(`DROP_FORGED_SOS`), but the real alarm never leaves the pole.

**Probe.** `PoleEdgeFilter`: the band is heard, a copy with a zeroed MIC is sent at t = 1 s, then the genuine SOS at
t = 2, 80 and 92 s. Result: forged forwarded; genuine **blocked at +1 s and +79 s**, forwarded only at +91 s.

**Why the split budget does not help.** Copied pseudonyms are "known" to the pole, so they draw on exactly the
budget meant to protect real wearables. The paper's sentence "invented pseudonyms use up only the second, and a
band standing near the pole still gets through" holds only for an attacker who does not copy what is broadcast.

**Fix.** Deduplicate on the whole frame, or on (pseudonym, MIC), instead of on the pseudonym alone. A forgery then
cannot shadow the genuine frame, whose MIC differs. Spend the per-minute budget per distinct (pseudonym, MIC) and
keep a small reserve for pseudonyms whose MIC has not been seen before. A test in `test_bloom_and_edge.py` should
pin this down.

### C2. Half of all wake tokens are rejected (confirmed)

**Where.** `src/rakshasutra/server.py:148` builds the token with `registry.expected_counter(uid, time)`;
`protocol.verify_wake_token` (`protocol.py:235-237`) accepts only the band's *current* slot.

**What happens.** The server learns c_init from a frame heard at some unknown point inside that slot, so the band
moves to c_init+1 up to 900 s before the server's Eq. 6 says it should. Receiving tolerates this through the
three-slot window. Sending does not: for a fraction φ/900 of every slot the band is one slot ahead of the server's
estimate, and it rejects the token. Here φ is how far into its slot the band was at pairing.

**Probe.** 2,000 random pairing phases and query times: **48.7% of tokens are rejected.**

**Fix.** Build the token with the slot that the band's most recent sighting resolved under (the resolver already
knows it: `candidates` holds `(uid, k)`). Alternatively, let the band accept c−1 and c with a replay cache. Add a
test that pairs mid-slot.

### C3. The separation check crashes (confirmed)

**Where.** `src/rakshasutra/server.py:144-146`. `separation_m` needs only one located parent and one located band,
but the wake-token loop then reads `registry.location[t.uid]` for **every** family member.

**Probe.** A family of a parent and two bands, where only the parent and one band have been heard, raises
`KeyError: 'b2'` as soon as they are 200 m apart. In a deployment, one band that has not yet been heard (just
paired, or failed) would take down the control room's event loop.

**Fix.** Skip members without a location, or send their token to the neighbourhood of their last known pole. Add a
test with an unseen member.

## Major

### M1. A MIC in the arrival tuple does not stop replay

WP l.303 says "Carrying the MIC in arrival reports would close this". Book §3.7 calls it "the remedy", and §6.6
costs it. The attack described there is a **recorded genuine frame** played back at another pole. That frame
carries a valid MIC, so verifying the MIC at the server rejects it no more than today. What a MIC in the tuple
does buy is protection against *invented or altered* tuples (see M2). Closing replay needs something the attacker
cannot copy:
- a fresh value per frame (which the paper already plans for SOS);
- binding the sighting to the receiving pole, for example by a challenge broadcast by the pole;
- or statistical checks across neighbouring poles.

Correct the sentence in both documents.

### M2. Anyone can flip the status bits of a tuple (confirmed)

`resolver.py:133` opens the sealed status byte of an arrival tuple by XOR with the keystream and keeps every flag
except SOS. Nothing authenticates it: the tuple lacks both the MIC and the battery byte that would let the server
recompute the synthetic nonce. XOR is malleable, so flipping bit 1 of byte 6 of a tuple on air flips "tether lost"
at the server. **Probe:** genuine flags 0, after the flip 2.

The paper says the status is "readable only with K_u" (Table 3). It should also say that in tuples it is
*writable* by anyone.

**Cheapest fix.** Send both sealed bytes, 9 bytes a tuple. The server can then recompute N from (s, b) and reject a
mismatch: a 16-bit integrity check, which is what the synthetic nonce is for. Otherwise, ignore tuple flags.

### M3. The coverage criterion is unstated, and it decides the PHY

The papers compare the 98% range with the **full** pole spacing:
- WP l.186–187: "at the high end it no longer covers poles 108 m apart";
- book §4.2: "Coded PHY covers poles 108 m apart, and 1M PHY would not with any comfort";
- book §12.1: "no longer reaches the next pole".

No criterion is stated, and the design does not need full-spacing range for most of what it does:

- **Arrivals** are decided by the −75 dBm gate (about 22 m), not by range. Everyone walks under every pole, so a
  pole always hears a passer-by well inside the 82 m of 1M PHY.
- **SOS** must reach *some* pole from anywhere on the track: at most half the spacing, 54 m, plus margin.
- Reaching *two* poles from anywhere (redundancy) needs the full spacing. That is a legitimate requirement, but
  it has to be stated and argued.

With the half-spacing criterion, on the paper's own numbers:

| Exponent n | 1M PHY range | Coded PHY range | Needed (½ spacing) |
|---|---|---|---|
| 2.15 (design) | 82 m | 174 m | 54 m |
| 2.6 (high) | about 38 m | 71 m | 54 m |

So 1M PHY is enough at the design value. Coded PHY is the safer choice if n is high, and n = 2.6 is not
"infeasible" for Coded PHY. The cost of the choice is large: battery life is 48.2 against 12.8 months warm
(book Fig. 8.1). On top of that, the 0.26 ms 1M packets collide far less in a crowd than Coded's 1.17 ms primary
plus 2.45 ms auxiliary (see M6).

The paper should state the criterion and redo the PHY argument; the right answer may be 1M PHY with a +8 dBm part.
**My second review called "2.6 → 71 m against 108 m spacing" decisive. That was the same error.**

### M4. SOS copies from several poles are not independent

`simulate.py:173` (`loss7 ** forwarders`) and WP l.444–446 treat the copies as colliding independently, giving a
1.2% first-attempt loss for three poles and 99.9% within 4 s. The opposite is the case:

- **The copies start together.** Every pole that hears the same advertisement forwards it "at once". The
  end-to-end walk sends all seven at `t + ToA`, so the copies start within milliseconds of each other on random
  channels.
  - With three copies on 8 channels, all three share one channel 1.6% of the time and destroy each other before
    any background traffic is counted.
  - With seven copies, some pair shares a channel 98% of the time.
- **The acknowledgements cannot all be sent.** Each copy is a *confirmed* uplink from a different device, so each
  needs its own downlink acknowledgement. Most of the 3 to 7 receive windows open at the same moment, and a
  half-duplex gateway sends one downlink at a time. The poles that get no acknowledgement repeat at SF9 3 s later,
  so every SOS triggers a burst of repeats in the cell. While the gateway transmits, it also hears no uplinks.

**Fix.**
- Add a random 0 to 500 ms forwarding delay at the pole. A copy that is not alone on its channel then still
  arrives.
- Send SOS copies unconfirmed. The control room deduplicates them anyway, and one acknowledgement multicast
  through Class C can cancel the repeats.
- Model both effects before quoting the multi-pole figures.

### M5. Residual false separations, and the latency in the abstract

There are three problems here:

- **The residual still swamps the control room.** With the recommended 30 s confirmation, 4 false alarms remain
  in about 19 family-hours (the number of family-hours is implied by 14 alarms at 0.73 per hour). That is about
  0.21 per family-hour. At the paper's scale of 2,000 or more families, that is roughly 400 false separations an
  hour, so "would swamp the control room" (WP l.466) applies to the recommended setting too.
- **The residual is not brief.** 60 s removes no more of them than 30 s, so the remaining false alarms last over a
  minute. "briefly" (WP l.466) and "for a few seconds" (book l.848) do not describe them.
- **Likely cause.** The server ignores departures (`server.py:84-85`), so a member whose arrival at the new pole is
  lost stays placed at the old pole until the next arrival gets through, about 86 s later.

**Fix.** Mark a location stale when the band appears in the pole's departure list or drops out of its Bloom
heartbeat, and do not flag a separation on a stale location. Report Poisson intervals: 4 events give a 95%
interval of about 1.1 to 10.2.

**The abstract** (WP l.43) quotes 113 s, the delay *without* confirmation, while the text recommends 30 s, which
gives 150 s. Quote the recommended setting.

### M6. Extended-advertising scan load is ignored

`kinematics.ble_frame_success` charges only collisions of the primary packet. On Coded PHY the data is in an
`AUX_ADV_IND` on a secondary channel. The scanner must follow each `AuxPtr` and stay there about 2.75 ms (offset
plus a 2.45 ms packet). During that time it misses other primary packets.

A rough self-consistent estimate (reviewer's, not from the repository) at 300 bands in range:
- 375 events/s, of which the model already loses 58% to collisions;
- following the decoded ones leaves the primary free about 70% of the time;
- with 5% auxiliary collisions, the per-frame success is about 0.28 rather than 0.42;
- EV capture is then about **84%** rather than the 95.0% reported.

The book mentions this qualitatively (§7.4). The white paper counts EV capture among its operational results
(l.88–89) and lists scanning only as a limitation. Model it, or drop the 300-wearable figure. M3 is relevant:
1M PHY legacy advertising has no auxiliary packet at all.

### M7. The capture model is optimistic, so the "bracket" is not one

`capture.py` lets a frame survive if it is 6 dB stronger, whenever it arrives. Bor et al., the source cited for the
6 dB figure, also report a **timing** condition: when the stronger frame arrives late in the weaker one, the
receiver is already locked and both may be lost (*to be checked against the paper before citing*). With no timing
condition the model sets a floor, not a range. With six cells the true loss can lie anywhere between 17.4% and the
36.7% of no capture.

Rephrase WP l.387–388 and book §6.4 as "about 5% to 17% with optimistic capture, up to 37% without", and add the
timing condition to the Monte Carlo.

### M8. The pole sketch delays SOS behind other uplinks

`rakshasutra_pole.ino:55-60` calls `node.sendReceive` for each queued uplink in turn, and each call blocks through
the receive windows, about 1 to 3 s. `drainOutbox` (l.124) sends the outbox first in, first out, so an SOS queued
behind two arrival chunks waits several seconds. The comment "an SOS queued by the scan callback leaves here within
10 ms" is wrong.

The SOS latency model (`simulate_sos`) also ignores a pole that is busy in its own receive windows. Give SOS its
own queue that goes first. Then either add the receive-window wait to the latency model, or state it as an
assumption.

### M9. Claims about the site have no source

The white paper's introduction and Chapter 1 of the book give site facts without citations:
- 9.5 to 10 million pilgrims a year;
- children under twelve and people over sixty are "the most likely to be separated";
- the Yatra Parchi read range of 1 to 3 m;
- shelters 3.2 m high and 4.5 m wide;
- poles "already standing along the shelters";
- INR 225–235 a band, with no bill of materials.

A referee will ask for a source for each, or for it to be labelled an assumption, like the radio values in
`params.csv`.

## Minor

- **m1.** The ±1-slot window is explained by crystal drift (WP l.242; book l.332, "drifts 1.7 s a day"). It is
  needed mainly because pairing happens part-way through a slot (up to 900 s); drift is a second-order effect.
  I checked that the window does cover this.
- **m2.** "Even then a listener learns the XOR of two status bytes, not which band they belong to" (WP l.283;
  book l.366). Wrong: both frames carry the same Rolling_ID. Say "nothing beyond that XOR".
- **m3.** "no readable status over the air" (WP l.514) leaves out the SOS bit. "No personal data are broadcast"
  (book l.865) is doubtful under DPDP: a pseudonym that the data fiduciary can resolve is arguably personal data.
  Say "no data that identify a person without the server's keys".
- **m4.** Audit A26 is marked "reproduced" after choosing the crowd size (150) that matches the first draft's
  99.4%. The draft gave no crowd size, so the verdict should be "open".
- **m5.** "No number … is typed by hand" (book l.918; README) is not true. About fifteen results are typed in
  the book:
  - "seven poles", "220 m", "113 m", "1.1 km", "45 kB", "800 years", "8.57";
  - "0.27 V", "6.4 mA", "2.3 … 13.6", "1.7 s", "811 ms", "38 ms", "twenty-five times".

  All are correct today but no test guards them. Generate them, or soften the claim.
- **m6.** "twenty-five times the whole budget of the child's band" (book l.663) compares with the 1M PHY budget
  (29.7 µA). The band runs Coded PHY, 113 µA, so the ratio is about 6.6.
- **m7.** README: "128 tests, about 15 seconds". The suite now takes about 100 s.
- **m8.** Bloom: (h1 + j·h2) mod 512 collapses to fewer than three probes when h2 ≡ 0 or 256 (mod 512), for 2 in
  512 identifiers. Negligible, but Eq. 6.1 is slightly optimistic.
- **m9.** The edge filter updates `nonce` and `sealed` on every hit but reports only the first. A status change
  such as "tether lost" or "low battery" reaches the server only at the next rotation (up to 15 min) or the next
  arrival. Say so.
- **m10.** Pseudonym rotation creates a re-arrival every 900 s, which the capacity model does not count. That is
  +6% at τ = 55 s, and it dominates in a stalled crowd.
- **m11.** `separation_m` takes the maximum over parents. With two parent tags, a child beside one parent is
  flagged. Use the maximum over bands of the minimum over parents.
- **m12.** "A wearable accepts at most one command in 30 s" and "its debug port is locked" describe firmware that
  does not exist. Say "is specified to".
- **m13.** `simulate_ev` puts the analytical crowd-survival factor into the "Monte Carlo", so its agreement with
  the formula is partly circular. The cell Monte Carlo checks the arithmetic of the collision rule, not its
  physics. Book §6.3 ("a check that does not use the formula") should say which.
- **m14.** "AES-CMAC is a pseudorandom function [RFC 4493]". The RFC specifies CMAC; the security result is Iwata
  and Kurosawa's OMAC (FSE 2003). Cite that.
- **m15.** "A Class A pole that sends an uplink every 15 s": a pole sends only when it has arrivals, otherwise the
  heartbeat every 60 s.
- **m16.** Wake-token latency can be estimated now. With a 5 ms window every 4 s and poles advertising the token
  every 20 ms, a window catches it about 19% of the time on Coded PHY. The median is then about 13 s and the mean about 21 s, well above
  the 2.5–5 s target. State this instead of "not calculated".

## What I checked and found right

- **Crypto.** AES-128 and CMAC: the key schedule, ShiftRows indexing, subkey doubling and padding.
- **Frame.** Layout, domain separation and the SIV-style check in `open_frame`. The collision bound q(q−1)/2^17.
  `find_counter`'s single-block CMAC shortcut.
- **Formulas.**
  - Time on air against AN1200.13, including the SOS at SF9 (226.3 ms);
  - pure-ALOHA and mixed-length loss;
  - the link budget (margin 20.3 dB at 50 m; free-space 109.3 dB at 8 km);
  - battery arithmetic (48.2 / 12.8 months);
  - the steady-state droop formula and the 895 µF;
  - the Bloom false-positive rate and the birthday clash of 10%;
  - Class A 173 s / 216 m.
- **Code behaviour.**
  - The hand-typed book numbers listed in m5 (all currently correct).
  - Pole table memory (about 44 kB).
  - The ±1-slot window *does* cover phase plus drift: my own drift probe found no failure.
- **Bibliography.** Every reference I checked exists and is correctly cited, including Rogaway and Shrimpton
  (EUROCRYPT 2006) and RFC 5297.

## What to do, in order

1. Fix C1–C3 in Python and C, each with a regression test.
2. Correct the claims in M1, M2, M5 (abstract and "briefly") and m2–m6, m12 and m14. These are text edits.
3. Re-argue the PHY choice with a stated coverage criterion (M3). This may change the design.
4. Model simultaneous SOS forwarding and acknowledgements (M4), scan load (M6) and capture timing (M7); give SOS
   its own queue in the sketch (M8).
5. Mark locations stale on departure or heartbeat loss, then rerun the separation study (M5).
6. Cite or label every site fact (M9).

Items 1 and 2 are a day's work; 3 and 4 are the substance of a revision 4.
