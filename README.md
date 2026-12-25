<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/banner.png"><img src="docs/img/hero.svg" alt="Rakshasutra: a thread through the crowd. A parent and a child walk a branching mountain route and take different tracks at a junction." width="100%"></picture></p>

<h1 align="center">Rakshasutra</h1>

<p align="center"><b>An open design for finding separated children and elders on a mountain pilgrimage route, without phones or cellular coverage. Every number recomputed by code you can run.</b></p>

<p align="center">
<a href="https://github.com/0xr4j/rakshasutra/actions"><img src="https://github.com/0xr4j/rakshasutra/actions/workflows/ci.yml/badge.svg" alt="tests"></a>
<img src="https://img.shields.io/badge/python-3.10%2B-3776ab" alt="python">
<img src="https://img.shields.io/badge/firmware-C99%20%C2%B7%20ESP32--S3-555" alt="firmware">
<img src="https://img.shields.io/badge/tests-185%20passing-2ea44f" alt="185 tests">
<img src="https://img.shields.io/badge/status-design%20%C2%B7%20nothing%20measured-C0271D" alt="status: design, nothing measured">
<img src="https://img.shields.io/badge/license-MIT-green" alt="MIT">
</p>

<p align="center">
<a href="https://0xr4j.github.io/rakshasutra/"><b>Website</b></a> ·
<a href="https://0xr4j.github.io/rakshasutra/explorer.html"><b>Open the explorer</b></a> ·
<a href="https://0xr4j.github.io/rakshasutra/results.html"><b>Results</b></a> ·
<a href="journal/STORY.md"><b>The story</b></a> ·
<a href="journal/GUIDE.md"><b>The guide</b></a> ·
<a href="docs/A-Thread-Through-the-Crowd-Rakshasutra.pdf"><b>The book</b></a> ·
<a href="docs/Rakshasutra-White-Paper-WP01.pdf"><b>White Paper WP-01</b></a> ·
<a href="AUDIT.md"><b>The audit</b></a>
</p>

<p align="center"><img src="docs/img/walk.gif" alt="A simulated parent and child reach a junction and take different tracks. Poles flash as they send uplinks, rings show where the server places each of them, and the control room flags the separation and then an SOS." width="88%"></p>

<p align="center"><sub>One simulated family at a junction. Every advertisement is a real signed frame, the poles run the real filter, and the server sees only 142 uplinks. After an early false alert, it flags the separation 123 s after they part and raises the SOS 0.1 s after the button is pressed.</sub></p>

> [!TIP]
> **Revision 5** routes HELP to the caller and tracks medical and guard responses separately.
> [Compare confirmation settings](docs/drill.html) or read the [daily log](journal/daily/2026-12-21.md).

> [!IMPORTANT]
> **This is a design. Nothing has been built or measured.** Every result here is *calculated* from a stated model or *simulated* with a fixed seed, and says which. It is a design study, not a safety system.

---

## Daily logs

[26 December 2026 · Website and results explorer](journal/daily/2026-12-26.md)

[21 December 2026 · Reliability review, changes and test results](journal/daily/2026-12-21.md) · [All entries](journal/daily/) · [Pilot and publication plan](journal/RESEARCH.md)

Revision 5 changes the Python reference and bench code. The downloadable PDFs are earlier snapshots. [Open the offline training replay](docs/drill.html) to compare confirmation settings. The current trace includes a brief false alert before the split. The delay above counts the first alert after the split. The 100-walk separation study disables manual SOS.

### Reproduce the reliability checks

```sh
python -m pytest tests -q
python experiments/reliability.py
python experiments/reliability.py --benchmark
python demo/build_web.py --pages-only
```

[Stress scenarios](results/reliability.json) include clustered loss, simultaneous calls and an outage. The benchmark times one family update after indexing, excluding startup and radio processing. The [training journal](src/rakshasutra/drill.py) simulates roles and persists until the SQLite file is removed. Use only the synthetic demo family.

## Contents

[Why we started](#why-we-started) · [Quickstart](#quickstart) · [How it works](#how-it-works) · [Where the numbers come from](#where-the-numbers-come-from) · [How we modelled it](#how-we-modelled-it) · [How we tested it](#how-we-tested-it) · [Results](#results) · [The audit](#the-audit) · [The mathematics](#the-mathematics) · [Firmware](#firmware) · [Python API](#python-api) · [Repository map](#repository-map) · [Reproduce everything](#reproduce-everything) · [Limits](#limits) · [Review and changes](#review-and-changes) · [Next](#next) · [Contributing and security](#contributing-and-security) · [Cite](#cite)

## Why we started

> **New here?** Read [the story](journal/STORY.md), the whole design told so a child can follow it, or [the guide](journal/GUIDE.md), the same design explained formally in plain language. Both are also [on the website](https://0xr4j.github.io/rakshasutra/story.html), with pictures.

A family walks a crowded mountain path to a shrine. A child lets go of a hand. Phones are in a locker at the top of the hill, the network is down in the valley, and the path forks twice. The cards issued at the gate say that the child entered, and nothing more.

Four ordinary facts about such a route defeat the trackers you can buy: no usable cellular network, passive RFID cards that are seen only at gates, long steel rain shelters that block radio, and phone-free zones near the sanctum. Rakshasutra, named after the protective thread tied on a wrist, turns the problem round. A coin-cell wristband only announces itself over Bluetooth, with an identity that changes every 15 minutes and a signature the server can check. Poles that already stand along the shelters listen, filter what they hear, and forward it over LoRaWAN.

The design began as a white paper. When we set out to publish it with code, we found we could not reproduce all of its numbers. So this repository is two things: a reference model of the design, and an [audit](AUDIT.md) of the paper's first draft, with the corrected values used everywhere.

## Quickstart

```bash
git clone https://github.com/0xr4j/rakshasutra.git
cd rakshasutra
pip install -e .
rakshasutra trace examples/attack_log.csv --registry examples/registry.json
```

```text
Rakshasutra 2026.11  |  8 uplinks from 4 poles, 3700 s
     10.0 s  ARRIVED       band-0421    pole 130 adhkuwari   
     20.0 s  FORGED_SOS    band-0421    pole 131 adhkuwari   MIC does not match; dropped
     21.0 s  FORGED_SOS    band-0421    pole 131 adhkuwari   MIC does not match; dropped
     30.0 s  DROPPED                    pole 200 sanjichhat  unknown or stale pseudonym
     40.0 s  SOS           band-0421    pole 131 adhkuwari   HELP priority alarm, MIC verified; heard by 1 pole(s), strongest here
     40.0 s  DISPATCH      band-0421    pole 131 adhkuwari   incident 1 (help): guard adhkuwari 1 sent to pole 131, 0 m along the track
     40.0 s  NOTIFY_PARENT tag-0421                          incident 1: parent location unknown or stale; it cannot be reached, call the guardian's phone on file
     70.0 s  ARRIVED       band-0421    pole 250 bhairon     5173 m in 30 s, 172.4 m/s
     70.0 s  SUSPECT       band-0421    pole 250 bhairon     faster than any vehicle on the track; possible replay
    100.0 s  ESCALATE      band-0421    pole 131 adhkuwari   incident 1: next guard post requested
    100.0 s  DISPATCH      band-0421    pole 145 himkoti     incident 1 (help): guard himkoti 1 sent to pole 131, 645 m along the track
    160.0 s  ESCALATE      band-0421    pole 131 adhkuwari   incident 1: guard supervisor alerted
   3700.0 s  DROPPED                    pole 250 bhairon     unknown or stale pseudonym
   3710.0 s  DROPPED                    pole 250 bhairon     unknown or stale pseudonym
  Last seen: band-0421 at pole 250 (bhairon), 70 s
  Dropped: 3 unknown or stale, 2 forged SOS
```

Forged alarms and stale frames are dropped. One replayed sighting is believed and flagged; that is a [stated limit](#limits). Other commands:

```bash
rakshasutra frame --key 000102030405060708090a0b0c0d0e0f --counter 17 --sos   # build a signed frame
rakshasutra frame --key 000102030405060708090a0b0c0d0e0f --counter 17 --sos --kind medical
rakshasutra respond --guard-spacing 500 # time from an SOS to a guard or medical team beside the caller
rakshasutra capacity --tags 3000        # load and loss of one gateway cell, four designs
rakshasutra airtime --bytes 15 64 200   # LoRaWAN time on air
rakshasutra battery                     # battery life and the cold buzzer pulse
rakshasutra link                        # BLE and LoRa link budgets under the roof
rakshasutra audit --results results/summary.json   # the white paper, recomputed
rakshasutra trace examples/adhkuwari_separation.csv --registry examples/registry.json
```

```text
One gateway cell: 3,000 wearables, 60 poles, 8 channels, SF7   (analytical model)
  design                                    load   frames lost
  Raw forwarding                         1060.8%    100.0%   [####################]
  Single-event arrivals                    45.3%     59.6%   [############........]
  15 s batching                            15.1%     26.0%   [#####...............]
  Rakshasutra (as specified)               18.9%     31.5%   [######..............]
  Rakshasutra without departure lists      12.5%     22.0%   [####................]
    Raw forwarding: Raw BLE forwarding: every ping becomes an uplink
    Single-event arrivals: One uplink per arrival, plus a raw list of IDs every 60 s
    15 s batching: Arrivals batched every 15 s, plus a raw list of IDs every 60 s
    Rakshasutra (as specified): 25-tag arrival chunks, departure lists and a 64-byte Bloom heartbeat
```

## How it works

<p align="center"><img src="docs/img/pipeline.svg" alt="Data path: a wristband sends a signed 15-byte frame; a pole under the roof reports arrivals once and a 64-byte Bloom heartbeat; LoRaWAN in the IN865 band carries it; the server resolves the pseudonym, verifies every SOS and measures distance on the route graph; alerts go out by a band-to-band tether, a Class C wake token and the control room." width="100%"></p>

<details><summary>The same diagram as a Mermaid flowchart</summary>

```mermaid
flowchart LR
    W["<b>1 · Wristband</b><br/>signed 15-byte frame<br/>new ID every 15 min<br/>SOS button, buzzer"] -->|BLE| P["<b>2 · Pole</b><br/>scans under the roof<br/>reports arrivals once<br/>64-byte Bloom heartbeat"]
    P -->|LoRaWAN IN865| S["<b>4 · Server</b><br/>resolves the pseudonym<br/>verifies every SOS<br/>distance on the route graph"]
    H["60 hub poles"] -->|fibre| S
    S --> A["<b>5 · Alerts</b><br/>Class C wake token<br/>control-room alarm"]
    W <-->|tether| T["Parent tag"]
```

</details>

The fifteen bytes a wristband sends every 800 ms:

```text
Frame (15 bytes)   5a ff 15 3c 34 fd c9 89 b1 e9 99 c0 75 7f 7b      slot 17 (not sent)
  Company_ID     5a ff          0xFF5A, low byte first
  Header         15             version 5, SOS pressed
  Rolling_ID     3c 34 fd c9    changes every 15 minutes
  Nonce          89 b1          changes whenever the sealed bytes change
  Sealed         e9 99          opened with the key: flags 01, band, 3.00 V, kind help
  MIC            c0 75 7f 7b    AES-CMAC over the slot and bytes 2 to 10
  Radio address  14:1b:8a:54:a8:dc
```

A pole does four things with what it hears:

1. **Forwards an SOS at once**, whole, so the server can verify its signature. At most ten a minute.
2. **Reports each wristband once**, when it arrives, in chunks of at most 25 every 15 seconds.
3. **Summarises who is still there** every 60 seconds as a 64-byte Bloom filter, so a frame never exceeds the 222-byte limit however dense the crowd.
4. **Holds no keys.** A stolen pole reveals no identity and cannot forge a wristband.

## Where the numbers come from

There is no measured data yet. Every input is listed in [`data/params.csv`](data/params.csv) with its status:

| Status | Count | Meaning |
|---|---|---|
| `PAPER` | 79 | a design value from White Paper WP-01; not measured |
| `STANDARD` | 7 | fixed by a specification (LoRaWAN regional parameters, Bluetooth Core) |
| `DEFINED` | 17 | an encoding the paper left open and this repository had to fix |
| `ASSUMED` | 24 | no source; chosen so that a calculation can run, and flagged where used |

The route follows the white paper's model of the Shri Mata Vaishno Devi trek: 22.5 km in six zones, 255 poles, 762 m to 2,017 m. Pole positions within a zone are schematic ([`data/poles.csv`](data/poles.csv)); it is not a survey.

## How we modelled it

**The signed frame.** AES-128 and AES-CMAC written out in plain Python and in C, checked against the FIPS 197 and RFC 4493 vectors and against an independent library. Code: [`cmac.py`](src/rakshasutra/cmac.py), [`protocol.py`](src/rakshasutra/protocol.py).

**Radio.** The white paper's log-distance model under the steel roof, turned into a margin, a delivery probability and a range. Code: [`linkbudget.py`](src/rakshasutra/linkbudget.py).

**Airtime and capacity.** Exact LoRa time on air for every frame size; Poisson arrivals at each pole; four forwarding designs; pure-ALOHA loss with mixed frame lengths. Code: [`lora.py`](src/rakshasutra/lora.py), [`capacity.py`](src/rakshasutra/capacity.py).

**The pole and the server.** The edge filter of Algorithm 2 and the verification of Algorithm 1, as running code. Code: [`edge.py`](src/rakshasutra/edge.py), [`resolver.py`](src/rakshasutra/resolver.py), [`server.py`](src/rakshasutra/server.py).

**People and power.** The Class A delay, the tether's scan window, capture of passengers at 20 km/h, the current budget, and the supply during a buzzer pulse as an RC circuit. Code: [`kinematics.py`](src/rakshasutra/kinematics.py), [`power.py`](src/rakshasutra/power.py).

## How we tested it

Nothing can be checked in the field yet, so every formula is checked against something that does not use the formula:

| Check | Against | Code |
|---|---|---|
| Frame bytes | RFC 4493 and FIPS 197 vectors, an independent CMAC library, and the C core on 200 random keys | `tests/test_crypto.py`, `tests/test_firmware.py` |
| Collision formula | a Monte Carlo cell: every frame of an hour put on air, 721,680 frames; agreement within 0.8 points | `simulate.py` |
| Edge filter | the C core and the Python reference fed the same ten busy minutes; uplinks must be identical | `tests/test_firmware.py` |
| Bloom false positives | direct counting | `tests/test_bloom_and_edge.py` |
| Buzzer droop | a time-stepped integration of the circuit | `tests/test_models.py` |
| Tether and vehicle capture | Monte Carlo against the closed form | `simulate.py` |
| Browser explorer | its JavaScript kernel against Python, under Node | `tests/test_demo_parity.py` |
| The whole chain | a simulated family walk through 48 poles | `simulate.family_walk` |

**185 automated tests** also pin the headline numbers, keep `data/params.csv` in step with the package, and fail if a saved result no longer matches the code. All seeds are fixed, so a rerun reproduces every saved result exactly.

## Results

**A crowd surge in one gateway cell** <sub>(calculated; 60 poles, 8 channels, SF7)</sub>

| Forwarding design | Frames lost with 500 wristbands | with 3,000 |
|---|---|---|
| One uplink per arrival, raw ID list every 60 s | 14.8% | 59.6% |
| Arrivals batched every 15 s, raw ID list | 8.8% | 26.0% |
| Rakshasutra as first specified (chunks, departure lists, Bloom heartbeat) | 14.7% | 31.5% |
| **Rakshasutra without departure lists** | 9.9% | **22.0%** |

<p align="center"><img src="docs/img/capacity.png" alt="Left: uplink frame loss against the number of wristbands in one gateway cell for four designs, with Monte Carlo points. Right: channel load of each design at 3,000 wristbands, by stream." width="100%"></p>

| Finding | Number |
|---|---|
| Airtime saved against one uplink per arrival | 72.5% (58.2% as first specified) |
| A raw ID list is too long for one frame | at 22% of poles with 3,000 wristbands in the cell; the Bloom heartbeat is always 64 bytes |
| Bloom heartbeat false positives | 1.6% with 50 wristbands at a pole, 8.7% with 100 |
| Loss in the deployed layout (about 32 poles per gateway, 5,000 wristbands on the route) | 7.5% |

**People who move**

| Check | Result |
|---|---|
| SOS, button to control room, under the 3,000-wristband surge <sub>(simulated)</sub> | median 0.7 s; 89% within 4 s; on fibre poles 95% within 0.8 s |
| Passenger at 20 km/h reported by a pole <sub>(calculated)</sub> | 97.1% with 150 other wristbands in range, 83.7% with 300 |
| Same passenger with accelerometer-gated slow advertising and a three-hit rule | at most 25% |
| Class A downlink in place of the tether and Class C | 173 s worst case: the person has walked 216 m |

<p align="center"><img src="docs/img/tether_ev.png" alt="Left: the tether scan window against how often the parent tag hears the band and how long it spends in false alarm. Right: capture of a passenger at 20 km/h against the crowd around the pole." width="100%"></p>

**When someone needs help** <sub>(simulated; responder values assumed)</sub>

A wearable sends **help** after a 2 s hold, **medical** after two holds or **fall** after an impact, 10 s of stillness and a 20 s cancellation window. HELP goes to the caller. A missing-child report requires separate operator confirmation. Guards and medical posts have independent 60 s acknowledgement timers. The model queues wearable feedback. Delivery still needs hardware validation.

| Check | Result |
|---|---|
| Button to a guard beside the caller, guard posts every 1 km | median 4.1 min; 55% within 5 min; the radio is 0.7 s of it |
| Same, guard posts every 500 m / every 2 km | median 2.3 / 7.2 min; 90% / 35% within 5 min |
| Button to a medical team, six medical posts / one every 1 km | median 14 / 4.2 min |

<p align="center"><img src="docs/img/emergency.png" alt="Time from the button until a responder is beside the caller, for several spacings of guard and medical posts." width="100%"></p>

**Radio and power** <sub>(calculated from design values)</sub>

| Check | Result |
|---|---|
| Bluetooth range under the roof at 98% delivery | 174 m on Coded PHY, 82 m on 1M PHY; poles stand up to 108 m apart |
| Same wristband heard by a pole mounted above the steel roof | 4.1 m |
| LoRa margin at 8 km behind one ridge | +16.1 dB with the whip above the roof, −4.4 dB with the antenna below it |
| Battery life on a CR2450, Coded PHY | 12.8 months at 25 °C, 9.0 at −5 °C |
| Battery life on 1M PHY | 48.2 months at 25 °C, 33.8 at −5 °C |

<p align="center"><img src="docs/img/power.png" alt="Left: battery life by PHY and temperature. Right: lowest supply voltage during a buzzer pulse in the cold against the size of the hold-up capacitor." width="100%"></p>

**In one sentence:** the limit of the system is LoRa airtime in a surge; batching does most of the work, a fixed-size Bloom filter keeps every frame legal, and three parts of the first design must change before hardware is built.

## The audit

The first draft of the white paper called its results empirical. Nothing had been measured. Each checkable number was recomputed from the paper's own equations and parameters:

| Verdict | Claims | Meaning |
|---|---|---|
| ✅ reproduced | 15 | the model gives the first draft's number |
| ✏️ differs | 16 | the model gives another number; the revised paper uses the model's |
| 🔧 design fix | 6 | the mechanism does not work as specified; the fix is stated |
| ❓ open | 5 | needs a datasheet check or a measurement |

The three mechanisms that do not work as first specified:

- **The tether's scan.** A 5 ms scan window every 5 s hears a band that advertises every 800 ms only 0.48% of the time, so the parent tag would be in false alarm 98% of the time. Fixed on paper by listening in step: the band adds a periodic advertising train and the tag wakes only for each packet, 1.4 µA and about 0.001 false alarms an hour ([`sync.py`](src/rakshasutra/sync.py)).
- **The cold buzzer.** A 100 µF capacitor behind a 42 Ω cold cell has a 4.2 ms time constant against a 100 ms pulse. The supply falls to 1.61 V, below the chip's 1.70 V. It needs 895 µF, or a pulse under 29.8 mA.
- **Departure lists.** They cost more airtime than the Bloom heartbeat saves. The first draft's 15.8% loss at 3,000 wristbands is 31.5% as specified and 22.0% without them.

All 42 entries with notes: [AUDIT.md](AUDIT.md), or the [audit page](https://0xr4j.github.io/rakshasutra/audit.html).

## The mathematics

**The signed frame** (protocol version 5). With tag key $K_u$ and slot counter $c$, which is never sent:

$$\mathrm{ID}_{u,c} = \mathrm{Trunc}_{32}\,\mathrm{CMAC}_{K_u}(\mathtt{0x01}\,\Vert\,c), \qquad \mathrm{MIC} = \mathrm{Trunc}_{32}\,\mathrm{CMAC}_{K_u}(\mathtt{0x04}\,\Vert\,c\,\Vert\,\text{bytes } 2 \ldots 10)$$

Status $s$ and battery $b$ are sealed with a synthetic nonce, so only the server can read them and a listener cannot see which flag changed:

$$N = \mathrm{Trunc}_{16}\,\mathrm{CMAC}_{K_u}(\mathtt{0x07}\,\Vert\,c\,\Vert\,s\,\Vert\,b), \qquad (s', b') = (s, b) \oplus \mathrm{Trunc}_{16}\,\mathrm{CMAC}_{K_u}(\mathtt{0x06}\,\Vert\,c\,\Vert\,N)$$

**Expected counter at the server**, with a three-slot window around it:

$$\hat c_u(t) = \left(c_{init} + \left\lfloor \frac{t - t_{pair}}{900} \right\rfloor\right) \bmod 65536$$

**Received power under the roof** (log-distance, shadowing $X_\sigma$):

$$P_{rx}(d) = P_{tx} - PL(d_0) - 10\,n\,\log_{10}(d/d_0) - L_{body} - X_\sigma$$

**LoRa time on air** for an application payload of $B$ bytes at spreading factor $SF$, coding rate 4/5:

$$T(B) = \frac{2^{SF}}{BW}\left(20.25 + \max\left(\left\lceil \frac{8(13+B) - 4\,SF + 44}{4\,SF} \right\rceil \cdot 5,\ 0\right)\right)$$

**Pure ALOHA with mixed frame lengths.** A frame of length $T_i$ among streams of rate $\lambda_j$ and length $T_j$ on $M$ channels is lost with probability

$$P_{loss,i} = 1 - \exp\left(-\frac{1}{M}\Big(T_i \sum_j \lambda_j + \sum_j \lambda_j T_j\Big)\right)$$

which is $1 - e^{-2G}$ for equal frames.

**Bloom heartbeat**, 512 bits, three probes, $n$ wristbands: $P_{false} = \left(1 - e^{-3n/512}\right)^3$.

**The buzzer pulse.** A cell of voltage $V_0$ and internal resistance $R$, a hold-up capacitor $C$, a pulse of current $I$:

$$V(t) = V_0 - I R \left(1 - e^{-t/RC}\right)$$

The capacitor only helps while $t \ll RC$.

Full derivations, each worked through with numbers, are in [the book](docs/A-Thread-Through-the-Crowd-Rakshasutra.pdf).

## Firmware

[`firmware/`](firmware) holds a portable C99 core with no dynamic memory: AES-128, AES-CMAC, the signed frame, the wake token, the Bloom heartbeat, LoRa time on air, and the pole's edge filter.

```c
rs_pole pole;
rs_pole_init(&pole, 1, -75.0);                        /* transit track: one hit, -75 dBm gate */
rs_pole_on_adv(&pole, payload, 15, rssi, now, send, NULL);   /* every advertisement heard */
rs_pole_flush(&pole, now, send, NULL);                /* every 15 s: arrivals and departures */
rs_pole_heartbeat(&pole, send, NULL);                 /* every 60 s: 64-byte Bloom filter */
```

- `rakshasutra_pole/rs_core.c`, `rs_core.h`: the core; compiled with `-Wall -Wextra -Werror -pedantic` and compared byte for byte with Python by `tests/test_firmware.py`
- `host_test.c`: the harness that test drives
- `rakshasutra_pole/rakshasutra_pole.ino`: an ESP32-S3 sketch (Coded PHY scan, the core, LoRaWAN). Bench sketch with a CI build target. No field tests.

The [wearable core](firmware/wearable/) runs on a host. Sensor drivers, a BLE transport and physical feedback still need board integration.

## Python API

```python
from rakshasutra import Registry, build_frame, derive_tag_key, parse_frame

master = bytes(range(16))                               # demonstration key only
key = derive_tag_key(master, b"band-0421", b"salt")
frame = build_frame(key, counter=17, flags=0x01)        # SOS pressed
print(frame.hex(" "), parse_frame(frame).sos)

server = Registry()
server.register("band-0421", key, c_init=17, t_pair=0.0)
print(server.resolve_frame(pole=131, frame=frame, rssi_dbm=-62, t=30.0))
# Result(status='OK', uid='band-0421', sos=True, location=131, flags=1, emergency=0, verified=True)
```

```python
from rakshasutra import capacity, power, lora

cell = capacity.cell_load("rakshasutra", tags=3000, departures=False)
print(f"{cell.load:.4f} {cell.loss:.4f}")                # 0.1245 0.2204
print(f"{lora.time_on_air(64) * 1000:.2f} ms")           # 138.50 ms
print(power.pulse_droop(capacitor_uf=100)["brownout"])  # True
```

## Repository map

```
rakshasutra/
├── src/rakshasutra/       the reference model
│   ├── cmac.py · protocol.py   AES-CMAC; the signed frame, radio address and wake token
│   ├── resolver.py · server.py identity resolution (Algorithm 1) and the control room
│   ├── edge.py · bloom.py      the pole's edge filter (Algorithm 2) and the 64-byte heartbeat
│   ├── lora.py · capacity.py   time on air, ALOHA loss, load of a gateway cell
│   ├── linkbudget.py           BLE and LoRa budgets under the steel roof
│   ├── kinematics.py · power.py   alerts and moving people; battery and the cold pulse
│   ├── trek.py                 the route as a graph of 255 poles
│   ├── simulate.py             Monte Carlo checks and the end-to-end family walk
│   ├── emergency.py            kinds of emergency, button and fall detector, dispatch, time to a responder
│   ├── audit.py · params.py    the audit; every parameter with its source
│   └── cli.py                  the `rakshasutra` command
├── firmware/              C core, host test, ESP32-S3 pole sketch
├── experiments/           one script per study, figures, README assets
├── tests/                 185 automated tests
├── data/                  parameters, zones and poles
├── results/               saved output of every study
├── generated/             numbers, tables and figures written from the results
├── examples/              a family walk and an attack log to replay
├── book/ · whitepaper/    LaTeX sources of the book and of WP-01
├── journal/               the story and the guide: the whole design for any reader
├── review/                five review rounds and the point-by-point responses
├── demo/                  sources of the website, the explorer and the 3D scenes
└── docs/                  website, explorer, story, guide and PDFs (GitHub Pages)
```

## Reproduce everything

```bash
pip install -r requirements.txt && pip install --no-deps -e .
make test         # 185 tests, about two minutes; compiles the firmware core and runs the browser kernel
make results      # every study, a few seconds, all seeds fixed
make examples generated assets
make book whitepaper site
```

Every result in the book, the white paper, this README and the website is written from the result files by script; worked examples in the text repeat a few steps by hand. This README is built from [`generated/README.tmpl.md`](generated/README.tmpl.md).

## Limits

- **Nothing is measured.** Roof loss, the path-loss exponent, body loss and the currents are design values. Every range and lifetime depends on them.
- **The route is schematic**, not a survey, and the work is not commissioned or endorsed by the Shrine Board.
- **Ordinary sightings are not authenticated.** Arrival reports carry no MIC, so a frame replayed at another pole inside its 45-minute slot window is believed, and the status bits in a report can be flipped on air (the server treats them as a hint). Only SOS frames are fully verified. The server flags impossible speeds.
- **A wristband can be followed within one 15-minute slot**, and whoever holds the server's master key can follow all of them.
- **The capacity model is simple:** Poisson movement, pure ALOHA, one spreading factor, and a capture rule with assumed parameters (`capture.py`). If a gateway hears all six cells' poles, loss in the planned layout rises from 7.5% to 37.5% without capture, or 28.2% with it.
- **The range depends on unmeasured values.** An SOS must reach one pole from anywhere (54 m) and ideally two (108 m). With a path-loss exponent of 2.6 under the roof, Coded PHY reaches 71 m, so one pole but not two, and 1M PHY 38 m; with every value at its bad end at once, 23 m (`results/coverage.csv`, `results/sensitivity_range.csv`).
- **A genuine SOS can be replayed** within its slot window. The server raises it and flags an impossible jump.
- **Bluetooth scanning in a dense crowd is modelled only roughly**, including the time a Coded PHY scanner spends following extended advertisements.
- **A pole cannot verify an SOS.** A sustained flood of forged frames that copy heard pseudonyms can use up its alarm budget.
- **False alerts remain uncertain.** At 30 s confirmation, the study recorded 0 false alerts across 19 simulated family-hours. The 95% Poisson interval for the expected count extends to 3.7. This small sample cannot establish the field rate.
- **Listening in step is modelled, not built:** with connectable advertising a command reaches a band in a median 1.6 s instead of 16 s, if the chosen chip supports it on the long-range PHY.
- **A channel reserved for SOS is a trade-off:** one channel traps alarms from several poles (23% within 4 s with seven); two cost routine capacity (22.0% → 28.2% loss in a surge). The shared channels stay.
- **Neither device has been field tested.** The pole compiles in CI. The wearable core still needs drivers and radio integration.
- This is research software and a design study. It is not a safety system and must not be relied on as one.

## Review and changes

Revision 2 of the white paper and the first edition of the book went through an AI-assisted pre-submission review in November 2026 (not a journal peer review). The review, a point-by-point response with the commit behind each fix, and the list of what is still open:

- [review/external-review-WP01-rev2.md](review/external-review-WP01-rev2.md): the review
- [review/RESPONSE.md](review/RESPONSE.md): what was fixed, what was only addressed, what is open, and where the review was wrong
- [CHANGELOG.md](CHANGELOG.md): every revision, from protocol version 5 and white paper revision 3 to revision 4

A second review of revision 3, written as a top-journal referee would, followed: [review/second-review-WP01-rev3.md](review/second-review-WP01-rev3.md). In response, the contributions were trimmed, the title shortened, a funding and interests statement added, the sealing argued against SIV with a nonce-collision bound, LoRa capture modelled, and operational metrics added: location error, staleness, and how fast and how often wrongly a separation is flagged. Measurements (W1) are still the open item that decides the venue.

A third review then read the code, the white paper and the book line by line: [review/third-review-full-audit.md](review/third-review-full-audit.md). It found three code defects, each reproduced by running the code. A forged SOS that copied a band's pseudonym could block the real one at a pole. About half of all wake tokens were addressed to the wrong slot. The control room crashed on a family member who had never been seen. It also found claims the models did not support. All are fixed or corrected, each code fix with a regression test (`tests/test_third_review.py`); the response is in [review/RESPONSE.md](review/RESPONSE.md#third-review).

A fourth review ([review/fourth-review.md](review/fourth-review.md)) found three smaller inconsistencies, all fixed with regression tests (`tests/test_fourth_review.py`): the SOS timing left out the pole's forwarding wait; a replayed old frame could misdirect a wake token; and the papers said the server reports a forged-SOS flood, which it did not. It now does.

A fifth review ([review/fifth-review.md](review/fifth-review.md)) read the emergency layer of revision 4. Its main finding: a parent tag's alarm was always read as "I have lost my child", even with the child at the parent's side, so a grandmother who felt faint had the guards sent to the child and her second hold brought no medical team. Revision 4 added a distance check. Revision 5 separates the missing-child report from personal HELP. Two smaller fixes and a new `respond` command came with it, each with a regression test.

## Next

<p align="center"><img src="docs/img/roadmap.svg" alt="Roadmap: reference model done in November 2026; protocol revision next; then bench radio, a prototype, a pilot and peer review." width="100%"></p>

The next number should be a measurement. Three inputs carry the radio chapter and can be measured in an afternoon under any galvanised iron shed: roof loss at 2.44 GHz and at 866 MHz, and the path-loss exponent beneath it. Timeline and rules fixed in advance: [ROADMAP.md](ROADMAP.md).

Have a GI shelter and an afternoon, experience with dense Bluetooth scanning, or a role in crowd safety? [Offer a measurement or field access](https://github.com/0xr4j/rakshasutra/issues/new?template=offer-data.yml).

## Contributing and security

Bug reports, measurements, design proposals and pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md) and the [code of conduct](CODE_OF_CONDUCT.md). To report a security problem privately, including a weakness in the protocol, follow [SECURITY.md](SECURITY.md).

## Cite

```
Jha R. A Thread Through the Crowd. Rakshasutra: Design, Model and Audit.
Self-published, 2026. https://github.com/0xr4j/rakshasutra
```

Citation metadata is in [`CITATION.cff`](CITATION.cff). Code under the MIT licence; the book and white paper under CC BY 4.0. Neither has been peer reviewed.

<sub>Raj Jha · independent researcher</sub>
