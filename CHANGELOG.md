# Changelog

## 2026.11-r3: protocol version 5, white paper revision 3

Changes made in response to a pre-submission review of WP-01 revision 2 ([review](review/external-review-WP01-rev2.md),
[response](review/RESPONSE.md)).

### Protocol (breaking: version 4 frames are rejected)
- The slot counter is no longer broadcast. The server recovers it at pairing from one frame.
- Status flags, role and battery are sealed with a synthetic nonce. Only the SOS bit is in clear.
- Wake tokens are addressed by their own pseudonym, not the advertised Rolling_ID.
- The radio address is a non-resolvable private address.
- Arrival tuples carry pseudonym, nonce, sealed status and RSSI. Still 8 bytes, so all airtime figures are unchanged.
- Python reference, C firmware core and browser kernel stay byte-identical.

### Pole and server
- The SOS budget is split: 10 a minute for pseudonyms the pole already hears, 10 for unheard ones.
- The control room flags an SOS that implies an impossible jump from the last sighting, and raises it anyway.
- A tuple whose pseudonym matches two bands is dropped as ambiguous. A whole frame is separated by its MIC.
- `Registry.pair()` pairs a band from one frame.

### Studies
- `sensitivity.py`: range against each unmeasured value, the worst case, RSSI gates against body loss, and
  neighbouring-cell interference.
- `simulate_sos(forwarders=k)`: SOS delay when several poles forward one alarm.
- 95% confidence half-widths for Monte Carlo losses and SOS shares.
- New results: `results/sensitivity_range.csv`, `results/interference.csv`; 17 new generated numbers.

### Papers
- WP-01 revision 3: DPDP §9 quoted correctly and the Rules 2025 cited; not-endorsed disclaimer; related work rewritten
  (26 references); sensitivity, interference and SOS diversity; fair Class A/B/C comparison; new Limitations section;
  ethics committee, oversight and e-waste.
- Book (first edition, revised): the same protocol and analysis changes; inline citations; an unsupported tether claim
  removed; the audit's verdict rule stated.
- PDFs in `docs/` rebuilt with Tectonic 0.17: white paper revision 3 (14 pages), book (46 pages).

### Tests
- 104 → 120 tests: the privacy properties of the frame, pairing, ambiguous pseudonyms, the SOS budget in Python and
  C, SOS jumps, and the sensitivity studies.

## 2026.11: first public release
Reference model, firmware core, book, White Paper WP-01 revision 2, audit and website.
