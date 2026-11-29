# Fourth review: after the third-review fixes

> **What this document is.** The fourth AI-assisted review (Claude, by Anthropic), written on 29 November 2026 at
> the author's request, of commit `1f67748`. It is **not** a journal peer review. It re-read the code changed by the
> third round, the papers and the website. Each finding marked **confirmed** was reproduced by running the code.
> What was done is in [RESPONSE.md](RESPONSE.md), under "Fourth review".

## Verdict

The project is in much better shape than at any earlier review:
- the three critical defects are gone and each has a regression test;
- the claims now match the code;
- the papers say plainly what is assumed, estimated or open;
- C, Python and the browser agree byte for byte.

No finding this round changes a conclusion. What remains are three smaller inconsistencies the third round
introduced or left behind, and stale claims on the website. The decisive gap is unchanged: **nothing is measured**.
Until roof loss and the path-loss exponent are measured under one real shed, the work is a careful design study, fit
for a mid-tier venue or a workshop, not a top journal.

## Findings

| ID | Severity | Where | Finding |
|---|---|---|---|
| F1 | Major | `simulate.py` `simulate_sos`, `family_walk` | The pole now waits a random time (0–500 ms in the third round) before forwarding an SOS. The simulation applies that wait only when several poles forward. The single-pole case, which gives the headline SOS figures (median, share within 4 s, 95th percentile), and the end-to-end walk forward at once. The headline is optimistic by about a quarter of a second on average. **Confirmed:** the single-pole median is identical with and without the wait. |
| F2 | Minor | `resolver.py` `resolve` | `last_slot` follows the latest report, so one replayed frame from an earlier slot drags the server's idea of the band's slot backwards. Wake tokens then go to the wrong slot again. **Confirmed:** after a replay of slot 100 the server addresses slots 100 and 101 while the band is in 101 or 102. |
| F3 | Minor | `server.py`, WP §4, book §6.1 | The papers say the server "counts forgeries per pole and shows the attack". It logs each forged SOS and keeps a per-pole count, but nothing tells the control room that a pole is under attack. |
| F4 | Minor | website (`demo/site.html`) | The site still has claims the papers no longer make: "ten million pilgrims a year" (the sourced figure is about 9.5 million); the RFID card "answers within 1 to 3 m of a turnstile", stated as fact; Coded PHY range set against the full pole spacing without the coverage criterion. |

## What is right

- The SOS de-duplication, the wake-token slots, the stale-location rule and the Bloom fix behave as described, in
  Python and C.
- The new scan, capture-timing and multi-pole models match their descriptions, and their closed forms match their
  Monte Carlo checks.
- The PDFs build cleanly, and the generated numbers in the text match the results files.
- The 140 tests pass locally and in CI.

## Fixes

1. Apply the forwarding wait in every SOS simulation and in the walk, using a separate random stream so that the
   separation study's random draws are unchanged.
2. Never move `last_slot` backwards. Compare modulo 2^16, because the counter wraps.
3. Raise one `SOS_FLOOD` event when a pole reports five or more forged SOS frames within a minute (at most one every
   five minutes per pole).
4. Correct the website text, and regenerate the website from the same numbers as the papers.
