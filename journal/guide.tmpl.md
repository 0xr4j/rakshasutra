# Rakshasutra: a plain-language technical guide

*What the system is, how each part works, what the numbers say and how sure we are of them.*

**Status.** Rakshasutra is a design study. Nothing described here has been built or measured. Every number is either **calculated** from a stated model or **simulated** by open code in this repository, and is marked as such. The white paper (WP-01) is the formal reference; this guide explains the same design in plain language and points to where each piece lives. A child-friendly version is [the story](STORY.md).

---

## Contents

1. [Purpose](#1-purpose)
2. [The problem](#2-the-problem)
3. [The system at a glance](#3-the-system-at-a-glance)
4. [The wristband and its 15-byte message](#4-the-wristband-and-its-15-byte-message)
5. [The pole: listening and filtering at the edge](#5-the-pole-listening-and-filtering-at-the-edge)
6. [The radio network](#6-the-radio-network)
7. [The control room server](#7-the-control-room-server)
8. [Alerts: tether, wake-up, SOS and dispatch](#8-alerts-tether-wake-up-sos-and-dispatch)
9. [Power](#9-power)
10. [Privacy, security and law](#10-privacy-security-and-law)
11. [Results in one table](#11-results-in-one-table)
12. [What is not known](#12-what-is-not-known)
13. [How the work was checked](#13-how-the-work-was-checked)
14. [The repository and how to reproduce it](#14-the-repository-and-how-to-reproduce-it)
15. [Glossary](#15-glossary)

---

## 1. Purpose

Rakshasutra aims to help find a child or an elderly pilgrim who is separated from their family on a long, crowded mountain pilgrimage route, without relying on mobile phones or a cellular network. The model route follows the Shri Mata Vaishno Devi trek in Jammu and Kashmir: about {{TrekKm}} km of track in six zones, from Banganga at 762 m to Bhairon Ghati at 2,017 m, with {{PolesTotal}} listening poles. The work is not commissioned or endorsed by the Shrine Board; the route is a model and an inspiration.

The name comes from the *raksha sutra*, the protective thread tied on the wrist.

## 2. The problem

Four properties of such a route defeat off-the-shelf tracking:

| Property | Why it breaks the usual tools |
|---|---|
| Congested or absent cellular coverage | GPS trackers and phone-based trackers need a data link to report anything. Crowd-sourced Bluetooth tags need other people's phones *and* their data links. |
| Passive RFID registration cards | A passive card is read only within about 1 to 3 m of a gate. Between gates the system knows nothing. |
| Long galvanised-steel rain shelters | Steel blocks radio. Satellites cannot be seen from below; a wristband under the roof cannot be heard from above. |
| Phone-free zones near the sanctum | Phones are deposited in cloakrooms. A found child cannot be reunited by calling a parent. |

The design therefore makes the *route* the sensor: wearables broadcast, and fixed infrastructure along the route listens.

## 3. The system at a glance

```
 wristband ──BLE, 15 bytes──▶ pole ──LoRaWAN, chunks──▶ hilltop gateway ──IP/MQTT──▶ control room
 (signed,                     (edge filter,             (8 channels,                (resolve identity,
  rotating identity)           no keys)                  IN865 band)                 locate, alert)
```

| Component | What it is | Main job |
|---|---|---|
| **Wristband** | A coin-cell Bluetooth Low Energy (BLE) beacon worn by a child or elder. | Broadcast a signed, rotating pseudonym every 0.8 s (every 0.2 s while SOS is held). |
| **Parent tag** | The same hardware in the "parent" role, carried by the accompanying adult. | Be located like a band; optionally listen for its child's band (the tether). |
| **Pole** | An ESP32-S3 microcontroller with an SX1262 LoRa radio, mounted under a rain shelter. | Hear bands, report each arrival once, summarise who is present, forward SOS at once. Holds no wearable keys. |
| **Gateway** | A LoRaWAN gateway on a hilltop ({{Gateways}} in the model). | Receive pole uplinks on 8 channels and pass them to the network server. Hub poles use fibre instead. |
| **Server** | Software in the control room. | Resolve pseudonyms to wearables, place each on the route graph, detect separations, verify and raise SOS alarms, send wake commands. |
| **Registration pad** | A listener at the counter. | Pair a band with its parent tag and record the band's clock. |

The key architectural idea is **split antennas**: the pole listens for Bluetooth *below* the steel roof, where the people are, and leads its LoRa antenna *through* the roof towards the hills. In the model this avoids about {{GiBle}} dB of roof loss at 2.44 GHz and {{GiLora}} dB at 866 MHz (both design values, not measured).

## 4. The wristband and its 15-byte message

### 4.1 Keys

Each wearable *u* receives at manufacture its own 128-bit key, derived from a master key held only by the server:

*K<sub>u</sub> = AES-CMAC(K<sub>master</sub>, UID<sub>u</sub> ‖ Salt)*

The debug port is then locked. Poles never hold the master key or any wearable key.

### 4.2 Time slots

The wearable keeps a 16-bit counter *c* driven by its 32.768 kHz crystal, incremented every 900 s (15 minutes). The counter is **never transmitted**. It enters every cryptographic derivation, so everything that identifies the band changes every slot.

### 4.3 The frame

| Bytes | Field | Content |
|---|---|---|
| 0–1 | Company ID | `0xFF5A`, a laboratory value, sent low byte first |
| 2 | Header | bits 0–3: protocol version (5); bit 4: SOS pressed (the only status sent in clear) |
| 3–6 | Rolling ID | first 32 bits of CMAC(*K<sub>u</sub>*, `0x01` ‖ *c*) |
| 7–8 | Nonce | 16-bit synthetic nonce, CMAC(*K<sub>u</sub>*, `0x07` ‖ *c* ‖ status ‖ battery) |
| 9–10 | Sealed | status byte and battery code, XORed with a keystream from CMAC(*K<sub>u</sub>*, `0x06` ‖ *c* ‖ nonce) |
| 11–14 | MIC | first 32 bits of CMAC(*K<sub>u</sub>*, `0x04` ‖ *c* ‖ bytes 2–10) |

The Bluetooth radio address also rotates each slot: 46 bits of CMAC(*K<sub>u</sub>*, `0x02` ‖ *c*), a *non-resolvable private address*.

**Why each piece is there:**

- **Rolling ID** lets the server look the band up quickly, while a listener without the key sees an unrelated random value every 15 minutes.
- **Sealed status** hides "tether lost", "low battery", "buzzer on" and the role (child or parent) from listeners. An earlier revision sent a "tether lost" flag in clear, which would have told anyone nearby that a child had just been separated; revision 3 removed it.
- **Synthetic nonce** means a change of status draws a fresh keystream, so a listener cannot tell which hidden flag changed.
- **MIC** lets the server reject forged frames. A pole cannot check it; the server does.
- **SOS in clear** exists because a pole holds no key but must recognise an alarm and forward it ahead of everything else.

### 4.4 Pairing and resolving

At registration the pad hears one frame. The server, which holds *K<sub>u</sub>*, tries all 65,536 counter values to find the band's current slot (a fraction of a second of work), checks the battery, and records the slot and the time. Afterwards it predicts the slot from elapsed time and keeps the identifiers for the previous, current and next slot of every wearable in a hash map. Among 10,000 wearables there is about a {{Clash}}% chance at any moment that two entries share a 32-bit identifier; whole frames are separated by their MIC, and an ambiguous short report is dropped.

## 5. The pole: listening and filtering at the edge

A raw list of everyone a pole hears would overflow LoRaWAN's 222-byte frame as soon as about 55 people shelter at one pole, and would flood the shared channels. The pole therefore runs an **edge filter** (WP-01 Algorithm 2; `src/rakshasutra/edge.py`, mirrored in C in `firmware/rakshasutra_pole/rs_core.c`):

1. **Accept** only 15-byte frames with the right company ID and protocol version.
2. **SOS first.** If the header's SOS bit is set, and rate limits allow (at most 10 per minute of each kind, each distinct frame at most once per 90 s), send the whole frame plus one byte of signal strength immediately, as a confirmed uplink, after a random wait of 0 to {{SosJitterMs}} ms. Repeat at a slower, longer-range setting (SF9) if not acknowledged.
3. **Gate by signal strength.** Ignore bands weaker than −75 dBm on tracks (about {{GateTrackM}} m) or −65 dBm in hubs, so each pole reports only its own "core zone".
4. **Count hits** and smooth the signal strength.
5. **Report an arrival once**, as an 8-byte tuple (identifier, nonce, sealed status, signal strength), when the hit count reaches 1 on tracks or 3 in hubs.
6. **Every 15 s**: send arrivals in chunks of at most 25 (200 bytes); move bands unheard for 90 s to a departure list.
7. **Every 60 s**: send a 64-byte **Bloom filter** of who is still present: three bits per band in a 512-bit array, at positions (CRC-16 + *j* × (FNV-1a OR 1)) mod 512 for *j* = 0, 1, 2.

The Bloom filter has a fixed size however dense the crowd. It never misses a band that is present, and says "present" for a band that is not with probability about {{BloomFifty}}% at 50 bands and {{BloomHundred}}% at 100 (calculated).

## 6. The radio network

**Bluetooth (band to pole).** The model uses the BLE link budget of WP-01 Eq. 2: +8 dBm transmit power, 40.2 dB loss at 1 m, path-loss exponent 2.15 under the roof, 14 dB body loss in a crowd and 4.2 dB shadowing at 98% delivery. That gives a range of about **{{RangeOneM}} m** on the 1M PHY and **{{RangeCoded}} m** on the long-range Coded PHY (calculated). An SOS must reach one pole from anywhere on the track, which needs {{HalfSpacing}} m with poles {{DepSpacing}} m apart, and ideally two poles ({{DepSpacing}} m). The range is very sensitive to the unmeasured exponent: from {{RangeLowN}} m to {{RangeHighN}} m on Coded PHY across the plausible range.

**LoRaWAN (pole to gateway).** Poles send in the Indian 865–867 MHz band on 8 channels. Every uplink occupies airtime; frames that overlap on a channel are lost (the model is pure ALOHA, with an optional capture effect where the stronger frame survives). Time on air: {{ToaSos}} ms for an SOS, {{ToaBloom}} ms for a heartbeat, {{ToaChunk}} ms for a full 25-arrival chunk.

**Capacity.** For a stress case of 3,000 wristbands in one 60-pole gateway cell (calculated):

| Design | Frames lost |
|---|---|
| One uplink per arrival | {{LossSingle}}% |
| 15 s batching | {{LossBatch}}% |
| Rakshasutra as first specified | {{LossRak}}% |
| Rakshasutra, departure lists dropped | **{{LossRakNd}}%** |

In the planned layout (32-pole cells, 5,000 wristbands on the route) the loss is {{DepLossNd}}%, about **{{CapOne}}%** once capture is counted, and up to {{CapSix}}% if a gateway also hears all five neighbouring cells. A lost arrival is not a lost person: the next pole reports again, and the heartbeat corrects stale positions.

## 7. The control room server

The reference server is `src/rakshasutra/server.py` (identity resolution in `resolver.py`).

- **Resolve.** Each report's Rolling ID is looked up among the three slots of every wearable. Whole frames (SOS) are verified by MIC; a forged SOS is counted against its pole and dropped.
- **Locate.** A wearable is placed at the pole that last reported it with the strongest signal. In simulation, the pole named is a median **{{LocErrMed}} m** from where a walker really is (95th percentile {{LocErrPnf}} m), and the report is a median {{LocAgeMed}} s old (simulated, {{LocWalks}} walks). With no radio loss at all the median error would still be {{LocErrPerfect}} m: most of the error comes from the pole spacing.
- **Measure along the route.** The route is a weighted graph. Distance between a band and its parent tag is measured along it, not in a straight line: consecutive pole numbers can be {{BranchExample}} km apart on foot across a fork.
- **Detect separation.** A separation is raised when the graph distance exceeds 200 m. A location is marked **stale** when the pole's heartbeat no longer lists the band, and no separation is flagged on a stale location. A 30 s confirmation is recommended: in {{SepWalks}} simulated full-stack walks of a family splitting at Adhkuwari, separations were flagged a median **{{SepMedianThirty}} s** after the split, with about {{SepFalseRateThirty}} false alarms per family per hour (simulated). Across 2,000 families that would still be about {{SepPerHourTwoThousand}} an hour, so a separation alert is a prompt to look, not an emergency.
- **Defend.** Five forged SOS frames at one pole within 60 s raise an **SOS_FLOOD** event for that pole (at most one per pole per 5 minutes). Replays cannot move a band's recorded slot backwards.

## 8. Alerts: tether, wake-up, SOS and dispatch

**Layer 1: the direct tether.** At pairing the parent tag receives the band's next 96 identifiers (24 hours). It scans periodically and sounds its own buzzer if it misses the band four times in a row, with no network involved. The audit found the first draft's scan (5 ms every 5 s) catches a whole advertisement only {{TetherHit}}% of the time, so the tag would be in false alarm {{TetherAlarm}}% of the time with the child beside it. A long enough window costs too much battery. **The fix, now specified and modelled (`sync.py`):** the child's band adds a Bluetooth *periodic advertising* train, one tiny packet every {{SyncInterval}} s at a fixed interval; the tag locks on at pairing and wakes only for each packet ({{SyncWindow}} ms). That costs the tag {{SyncTagUa}} µA instead of {{TetherUa}} µA, gives about {{SyncFaHour}} false alarms an hour with 150 bands nearby, and notices a child out of range after {{SyncDelay}} s.

**Layer 2: wake tokens.** On a separation or a guard's request, the server sends an 8-byte signed wake token to the poles within two hops of the band, which broadcast it. The band opens a 5 ms listening window every 4 s, so it catches a repeated token only about {{WakeHit}}% of the time per window and the median wait is about {{WakeMedian}} s (calculated). **The fix:** the band's advertising becomes *connectable*; after each advertisement it listens about half a millisecond, and a pole holding a command connects at once and writes the token. A command then arrives a median **{{CmdMedian}} s** after the server decides, {{CmdFive}}% within 5 s (simulated, assuming 1 s for the command to reach the poles), and the band's battery life is unchanged because this replaces the blind scan. Poles also connect to random bands with dummy tokens so a listener cannot tell who is being paged, and a band accepts at most one connection every 10 s. The server sends tokens for both the band's last resolved slot and the next, because the band can be one slot ahead of the server's prediction.

**SOS.** Holding the button sets the SOS bit and speeds advertising to every 0.2 s. A pole forwards the whole signed frame ahead of all other traffic, after a random 0–{{SosJitterMs}} ms wait so that several poles' copies do not collide. The server verifies the MIC before raising the alarm. In simulation an SOS reaches the control room in a median **{{SosMedian}} s**; within 4 s in **{{SosFour}}%** of cases with one forwarding pole and **{{SosFourThree}}%** with three (simulated). In the simulated walk, {{WalkSosPoles}} poles heard one SOS.

**Emergencies: what kind, and who is sent.** An alarm on a screen is not help; a person beside the caller is. Revision 4 adds what happens around the button (`src/rakshasutra/emergency.py`):

- **Kind, sealed.** Bits 5–6 of the sealed status byte say *help* (lost or unsafe), *medical*, or *fall*. A listener sees only the SOS header bit. Older frames read as help.
- **Pressing.** A {{EmHold}} s hold raises help; a second {{EmHold}} s hold starting within {{EmSecond}} s of letting go upgrades it to medical. Taps do nothing. Help is sent at once and upgraded, never delayed.
- **Falling.** An impact above {{EmImpact}} g followed by {{EmStill}} s of stillness makes the band buzz for {{EmCancel}} s; a press cancels, otherwise it raises a fall ({{EmFallDelay}} s after the impact). The thresholds are assumed and untested on real falls.
- **Dispatch.** Help sends the nearest guard post along the track; medical and fall send the nearest medical post and guard. A child's help makes the family's parent tag buzz. A parent tag's help while its child is 200 m or more away (or the family is flagged as separated) is read as "I have lost my child": guards go to the child's last pole and the child's band is told to buzz. With the child beside them, the parent is helped themself, and a second hold brings a medical team to the parent in either case. Unacknowledged after {{EmEscalate}} s, the incident goes to the next posts, then to the supervisor. An acknowledgement sends "help is coming" to the caller's band.
- **Time to a responder** (simulated; responder values assumed: acknowledgement mean {{EmAckMean}} s, {{EmNoAck}}% unanswered, walking {{EmSpeed}} m/s). With guard posts every {{EmSpacing}} m, a guard is beside the caller a median **{{EmGuardMin}} min** after the button, {{EmGuardFive}}% within 5 min. The radio is under a second of that; about {{EmWalkShare}}% is walking. Posts every 500 m give {{EmGuardHalfMin}} min and {{EmGuardHalfFive}}% within 5 min. Six medical posts are too few for the long lower tracks (median {{EmMedMin}} min); one every kilometre gives {{EmMedSpacedMin}} min.

## 9. Power

The wearable runs on one CR2450 coin cell (620 mAh). With the long-range Coded PHY it lasts about **{{LifeWarmCoded}} months** at 25 °C and {{LifeColdCoded}} months at −5 °C; on the 1M PHY about {{LifeWarm}} months (calculated, design currents). At −5 °C the cell's internal resistance makes a 32 mA buzzer pulse pull the supply to {{DroopUnbuf}} V, below the chip's 1.70 V reset, unless a hold-up capacitor of about {{CapNeed}} µF is fitted. Poles are mains-powered, which is what lets them listen continuously.

## 10. Privacy, security and law

**What a listener on the route can learn:** that some Rakshasutra wearable is nearby, its signal strength, and, while the button is held, that it is calling SOS. **What they cannot learn without the key:** who it is, whether it is a child's or a parent's, its battery or tether state, or that two sightings 15 minutes apart are the same band.

**What the protocol does not protect against:** tracking a band continuously within one 15-minute slot by following it physically; a radio jammer; theft of the server's master key. A stolen pole yields no wearable keys. Ordinary (non-SOS) sightings are reported as short tuples without a MIC, so replaying them can create false sightings; this is listed as still open. A genuine SOS can be replayed within its slot window; the server raises it and flags the impossible jump.

**Law and ethics.** Section 9 of India's Digital Personal Data Protection Act, 2023 requires verifiable consent from a parent or guardian before a child's data are processed, and prohibits tracking of children unless an exemption applies. The 2025 Rules exempt some purposes, child safety among them; whether a shrine authority running this system falls within an exemption is a legal question the white paper does not settle, and it must be settled with counsel before any pilot. Whatever the answer, the design records a guardian's consent at registration, keeps only a first name, a band identifier, a guardian's phone number and the card number, and deletes location trails within 24 to 72 hours of the band's return. Whoever holds the master key and the pairing table can follow every band, so the key stays in hardware under the operator's control and every query is logged. A pilot with children needs ethics-committee approval. Coin cells are dangerous if swallowed, so bands are sealed with no battery door. Lookup kiosks in phone-free zones answer only to the family's own card or tag.

Physical safety comes first: a separation alert sends a person to look. The system does not replace guards, announcements or lost-and-found counters.

## 11. Results in one table

| Quantity | Value | Kind |
|---|---|---|
| Uplink loss, 3,000 bands in one 60-pole cell (revised design) | {{LossRakNd}}% | calculated |
| Uplink loss, planned layout with capture | {{CapOne}}% | calculated |
| SOS to control room, median | {{SosMedian}} s | simulated |
| SOS within 4 s, one / three forwarding poles | {{SosFour}}% / {{SosFourThree}}% | simulated |
| Location error, median (95th percentile) | {{LocErrMed}} m ({{LocErrPnf}} m) | simulated |
| Separation flagged after, median, 30 s confirmation | {{SepMedianThirty}} s | simulated |
| Bluetooth range under the roof, 1M / Coded PHY | {{RangeOneM}} m / {{RangeCoded}} m | calculated |
| Passenger capture at 20 km/h, 150 / 300 bands nearby | {{EvCap}}% / {{EvCapDense}}% | calculated |
| Battery life, Coded PHY, 25 °C / −5 °C | {{LifeWarmCoded}} / {{LifeColdCoded}} months | calculated |
| Bloom false positive, 50 / 100 bands | {{BloomFifty}}% / {{BloomHundred}}% | calculated |
| Command to a band (buzz, "help is coming"), median: blind scan / listening in step | {{WakeMedian}} s / {{CmdMedian}} s | calculated / simulated |
| Tether false alarms per hour, 150 bands nearby, listening in step | {{SyncFaHour}} | calculated |
| Button to a guard beside the caller, median (posts every 1 km / 500 m) | {{EmGuardMin}} / {{EmGuardHalfMin}} min | simulated |
| Button to a medical team, median (six posts / one every 1 km) | {{EmMedMin}} / {{EmMedSpacedMin}} min | simulated |

## 12. What is not known

- **The radio under a real steel shed.** Roof loss, the path-loss exponent and body loss in a crowd are design values. Range, and with it the pole spacing, depend most on the exponent. A single afternoon of measurement under one shelter would settle the biggest uncertainty.
- **The radio chip.** The paper's chosen chip is specified to +4 dBm, not the +8 dBm the link budget assumes.
- **LoRa ranges** to the hilltop gateways across the real terrain.
- **Listening in step on real chips.** The tether and commands to a band now rely on Bluetooth periodic advertising and connectable extended advertising; whether the chosen chip supports them on the long-range PHY is unconfirmed.
- **A channel for SOS.** Reserving one LoRa channel helps a lone pole ({{ResOneLone}}% within 4 s) but makes copies from seven poles collide ({{ResOneSeven}}%); two channels work but raise routine loss in a surge from {{LossRakNd}}% to {{ResTwoLoss}}%. The shared channels stay.
- **Replay inside a slot.** Signed sightings (an option: loss in a surge {{SignedLoss}}% instead of {{LossRakNd}}%) stop forged and altered sightings, but a recorded genuine frame still verifies within its slot.
- **Replay of ordinary sightings**, which are not individually signed.
- **Fall detection and response times.** The fall thresholds, how fast posts acknowledge and how fast responders walk are assumed; the fall detector's false-alarm rate is unknown.
- **The false-separation rate** in a real crowd, which decides how a control room should treat an alert.

## 13. How the work was checked

The white paper's first draft made {{AuditTotal}} checkable numerical claims. Each was recomputed by the code in this repository; the first draft could stand behind only {{AuditRep}}. After four review rounds, each read the way a strict referee would and each answered point by point in `review/`:

| Status | Claims |
|---|---|
| Stand as first stated | {{NowStands}} |
| Corrected to the model's number | {{NowCorrected}} |
| Fixed in the design or the code | {{NowFixed}} |
| Fix specified but not built | {{NowSpecified}} |
| Still open | {{NowOpen}} |

The full list is in [AUDIT.md](../AUDIT.md). The reviews are AI-assisted pre-submission reviews, not journal peer review. {{Ntests}} automated tests check the Python model, the C firmware core and the browser code against each other.

## 14. The repository and how to reproduce it

| Path | Contents |
|---|---|
| `src/rakshasutra/` | The Python reference model: protocol, CMAC, edge filter, Bloom filter, LoRa airtime, capacity, capture, link budget, power, kinematics, route graph, resolver, server, emergencies and dispatch, simulations, audit. |
| `firmware/rakshasutra_pole/` | The pole firmware for ESP32-S3 + SX1262, with a portable C core tested against Python. |
| `data/` | Parameters (`params.csv`, each with its source) and the route: zones and the {{PolesTotal}} poles. |
| `experiments/` | Scripts that run every study and draw the figures. |
| `results/` | The saved outputs every number is read from. |
| `generated/` | Script that turns results into the numbers used by the papers, README, site and this guide. |
| `whitepaper/`, `book/` | LaTeX sources of WP-01 and the book. |
| `demo/` | Website and explorer templates. |
| `journal/` | This guide and the story. |
| `review/` | Four review rounds and the responses. |
| `tests/` | The test suite. |

```
git clone https://github.com/0xr4j/rakshasutra && cd rakshasutra
pip install -r requirements.txt && pip install -e .
make test        # the test suite
make results     # every study, seeds fixed
make generated   # numbers, tables, AUDIT.md and the README
make site        # the website, this guide and the story
```

## 15. Glossary

| Term | Meaning |
|---|---|
| **AES-CMAC** | A standard way of producing a short, unforgeable tag from a key and a message, built on the AES cipher. |
| **ALOHA** | A channel model in which senders transmit without coordinating; overlapping frames are lost. |
| **BLE, 1M PHY, Coded PHY** | Bluetooth Low Energy; its normal data rate, and its slower, longer-range mode. |
| **Bloom filter** | A fixed-size bit array that answers "is this item in the set?" with no false negatives and a small rate of false positives. |
| **Capture effect** | A LoRa receiver can still decode the stronger of two overlapping frames if it is enough stronger. |
| **Class A / C** | LoRaWAN device classes: A listens only after sending; C listens continuously (used by poles for wake tokens). |
| **Core zone** | The area close enough to a pole for it to report a band as its own (signal above the gate). |
| **Dispatch / escalation** | Sending the nearest suitable post to an incident; sending the next one, then the supervisor, if nobody acknowledges. |
| **Edge filtering** | Reducing data at the pole, before it uses shared airtime. |
| **Gateway** | A LoRaWAN base station that receives uplinks from many poles. |
| **LoRa / LoRaWAN** | A long-range, low-power radio modulation, and the network protocol built on it. |
| **MIC** | Message integrity code: the 4-byte signature at the end of each frame. |
| **Median, 95th percentile** | The value half of results are below; the value 95% of results are below. |
| **Nonce** | A number used once, here derived from the content so that identical frames stay identical. |
| **Pseudonym / Rolling ID** | A changing identifier that only the key holder can link to the wearable. |
| **SF7, SF9** | LoRa spreading factors: higher is slower but reaches further. |
| **Slot** | A 15-minute period during which a band's identifiers stay the same. |
| **Stale location** | A position the server no longer trusts because the pole's heartbeat stopped listing the band. |

---

*Rakshasutra · Raj Jha, independent researcher · code under the MIT licence, text under CC BY 4.0. A design study, not a safety system. This guide is written from `journal/guide.tmpl.md` with numbers filled from `generated/numbers.json`.*
