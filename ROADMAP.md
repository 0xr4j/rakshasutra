# Rakshasutra roadmap

<p align="center"><img src="docs/img/roadmap.svg" alt="Roadmap timeline" width="100%"></p>

[Revision 5 work log](journal/daily/2026-12-21.md) · [Pilot design](journal/RESEARCH.md)

### Outstanding work before a pilot

- Integrate wearable drivers. Measure BLE synchronization, battery current, feedback delivery, radio coverage and motion data.
- Verify staffing and travel times. Rehearse independent assistance during network loss.
- Test provisioning, persistent queue recovery, authenticated operator access, retention across backups and reassignment with new journey IDs. The synthetic journal is unsuitable for personal data.
- Review accessible interaction with adult volunteers before considering vulnerable populations.

Each stop ends in something finished and public. A peer-reviewed paper comes last, once measurements stand.

| When | Stop | Output | Status |
|---|---|---|---|
| November 2026 | Reference model | Python package and command line, C firmware core, Monte Carlo simulations, browser explorer, the book, White Paper WP-01 revision 2, and the audit of the first draft | Done |
| November 2026 | Protocol version 5 | No slot counter on air; status, role and battery sealed; wake tokens on their own pseudonym; a non-resolvable private address; WP-01 revision 3 | Done |
| November 2026 | Emergencies | A sealed kind of SOS (help, medical, fall), fall detection, dispatch to the nearest guard and medical posts with escalation, a parent's lost-child alarm, and a response-time study; WP-01 revision 4 | Done |
| November 2026 | Weak points | Listening in step for the tether and commands (modelled), the SOS-channel trade-off studied, signed sightings as an option, deletion after 72 h | Done (model) |
| Next | Protocol revision | Signed sightings or not, decided with measured capacity; no departure lists; a fresh value in each SOS frame | Not started |
| Planned | Bench radio | Roof loss and range under a galvanised iron shed; scanner capacity with many beacons; currents of the chosen chip; a coin cell in the cold | Planned |
| Planned | Prototype | Ten bands, three poles, one gateway; the pole sketch brought up on hardware; wristband firmware | Planned |
| After that | Pilot | One zone of a real route, with the authority's permission and a legal review under the DPDP Act | Planned |
| After that | Peer review | A paper built on measurements | Planned |

## Why the protocol must be revised first

The audit of the first draft found mechanisms that do not work as specified. Building hardware around them would waste it.

- **The tether cannot scan for 5 ms every 5 s.** It would almost never hear the band. A window long enough to be certain costs 25 times the band's whole power budget. Bluetooth periodic advertising lets the listener wake exactly when a packet is due; the same fix serves the band's scan for wake tokens.
- **Ordinary sightings are unsigned.** Carrying the MIC in each sighting (14 bytes, 14 a chunk) lets the server drop forged or altered ones; it does not stop a recorded genuine frame being replayed inside its slot. Implemented as an option; it costs capacity.
- **Departure lists cost more airtime than they are worth.** Departure is already implied by the next arrival and by the heartbeat.
- **An SOS shares its channels with routine traffic.** Studied: one reserved channel helps a lone pole but traps copies from several poles; two work but cost routine capacity. The shared channels stay.
- **The buzzer browns out in the cold.** The pulse current must come down, or the capacitor must grow tenfold.
- **The radio chip named in the paper is specified to +4 dBm, not +8 dBm.** The part and its currents must be fixed from datasheets.

## Rules fixed in advance

- Measured results are reported beside the calculated ones, whichever way they fall.
- Calculated results are labelled calculated, simulated results simulated. A result is called measured only when the raw data are in `data/`.
- Every number in a report is written from result files by script.
- A change to the model that moves a headline number changes the pinned test in the same commit, with the reason.
- No personal data about any real pilgrim enters this repository.

## Open tasks

- [x] AES-CMAC and frame layout pinned against RFC 4493 and the C core
- [x] Capacity model checked against Monte Carlo
- [x] Edge filter in C, compared byte for byte with Python
- [x] Every checkable number of the first draft audited
- [x] Browser explorer in step with the Python reference
- [x] Periodic-advertising tether modelled (`sync.py`); firmware next
- [x] Signed sightings implemented as an option; capacity recomputed
- [x] Commands to a band by connection modelled (median about 1.6 s, simulated)
- [x] A returned band's data deleted after 72 h (`ControlRoom.purge`)
- [ ] Bluetooth scanner capacity in a dense crowd modelled, then measured
- [ ] Roof loss and path-loss exponent measured under a GI shed
- [ ] Pole sketch brought up on an ESP32-S3 with an SX1262
- [ ] Wristband firmware
- [x] Kind of emergency sealed in the frame; dispatch and escalation in the control room
- [ ] Fall detector tuned and tested on recordings of real falls and of ordinary movement on steps
- [ ] Responder acknowledgement times and walking speeds measured in a drill; real post positions

## What would help

| Need | Why |
|---|---|
| A galvanised iron shelter, two BLE boards and a LoRa pair for an afternoon | the three radio parameters everything rests on |
| Experience with extended-advertising scanning at hundreds of devices | the least-modelled part of the design |
| A cold chamber or a winter night, and a few CR2450 cells | internal resistance and the buzzer pulse |
| People who run crowd safety at a shrine or a large gathering | whether the design answers the real problem |
| Guards or first-aid teams willing to time a drill | how long acknowledging and walking to a caller really take |
| Accelerometer recordings of falls and of ordinary walking on steps | whether the fall alarm is quiet enough to trust |

Have any of these? Open an issue with the "Offer a measurement or field access" form.
