# Changelog

## 2026.11-r4.5: the films taken out of the repository

- The rendered films (`docs/video/`) and the website's film section are removed; `docs/video/` is ignored. The scripts
  in `video/` and the storyboard stay, so the films can be rendered locally. Earlier commits still contain the files.

## 2026.11-r4.4: the film in 1080p, in English and Hindi

- Both films are 1920×1080: every drawing call scales from the layout to the output, so text and lines stay sharp.
- Narration by neural text-to-speech instead of the robotic Windows voice: Prabhat (English) and Madhur (Hindi),
  through `edge-tts`. The Hindi film has Hindi captions, shaped by the browser.
- The website's film section has an English / हिन्दी switch.

## 2026.11-r4.3: the film

- **The rescue cut** (`docs/video/rakshasutra-rescue-cut.mp4`, about 2 min 16 s): the storyboard rewritten as one lost
  child's night against a running clock (the ping over the ridge, the secret name, the separation, the tether, a
  silent SOS beat, the guard running, the honest ending), rendered by code from the site and the model's numbers.
  On the website under "The film".
- `video/capture.py` captures the website shots with headless Edge or Chrome; `video/make_film.py` makes the
  narration (a synthetic draft voice), the synthesised soundtrack, the frames and the MP4.
- The storyboard keeps the calm four-minute documentary cut beside the rescue cut.

## 2026.11-r4.2: the weak points, and a video storyboard

- **Listening in step** (`sync.py`), the fix for the tether and for every command to a band, modelled with standard
  Bluetooth 5 features: the child's band adds a periodic advertising train every 4 s and the parent tag wakes only for
  each packet (1.4 µA, about 0.001 false alarms an hour with 150 bands nearby, against a blind scan in false alarm
  almost all the time); the band's advertising becomes connectable and a pole holding a command connects and writes it
  (median 1.6 s instead of about 16 s, battery life unchanged). Chip support and the downlink delay are assumptions.
- **A channel reserved for SOS, studied** (`results/sos_channel.csv`): one channel helps a lone pole but traps copies
  from several poles; two work but raise routine loss in a surge from 22.0% to 28.2%. The shared channels stay. The
  study also found that repeats with a fixed spacing can lose an alarm on a single channel; `retry_jitter_s` models
  LoRaWAN's random retry wait.
- **Signed sightings** as an option: 14-byte sightings with the frame's MIC on FPort 4, verified by the server, which
  drops forged or altered ones; loss in a surge 32.9% against 22.0%. Replay inside a slot is still possible.
- **Deletion:** `ControlRoom.return_band` and `purge` forget a returned band after 72 h, as the papers promised.
- **Video storyboard** (`journal/STORYBOARD.md`, `docs/storyboard.html`): fourteen scenes, about four minutes, with
  narration, shots from the website and explorer, sound, and what the film must not claim.
- Nine new tests; the papers, journals, site, README and roadmap updated.

## 2026.11-r4.1: fifth review, 3D, and a tidier repository

- **Fifth review** ([review](review/fifth-review.md)) of the emergency layer, each fix with a regression test:
  a parent tag's HELP is read as a lost child only when the child is 200 m or more away along the track (or the
  family is flagged as separated); a parent who reported a lost child and then holds twice gets a medical team at
  their own pole; a repeated SOS joins the caller's open incident instead of opening a second; a parent tag that was
  never located is reported as unreachable instead of "told to buzz".
- **Command line:** `rakshasutra frame --kind medical|fall` and a new `rakshasutra respond` for the response-time study.
- **3D** (`demo/scenes3d.js`, Three.js from a CDN, with text fallbacks): the route as a mountain built from
  `data/poles.csv`, with lit poles, moving bands and SOS rings; the wristband taken apart; and in the explorer, the
  mountain as a backdrop and a pole's radio dome that follows the range sliders. Each scene draws only while on screen
  and holds still for reduced motion.
- **Repository:** a pull-request template, a design-proposal issue form, contact links, a code of conduct, package
  URLs and classifiers, generated files kept out of the language bar, and an updated roadmap and README.
- Every study was rerun from scratch; the saved results reproduce.

## 2026.11-r4: emergencies, from the button to a person beside you

- **Kind of emergency, sealed:** bits 5-6 of the sealed status byte carry help, medical or fall. A listener still sees
  only the SOS header bit. Frames with the bits at zero are unchanged and read as help; the unused value and bit 7 are
  rejected.
- **The button:** a 2 s hold raises help; a second hold within 3 s upgrades it to medical, without delaying the help
  already sent. Taps do nothing.
- **Fall detection** (assumed thresholds, untested on real falls): impact, 10 s of stillness, 20 s of buzzing that a
  press cancels, then a fall alarm.
- **Dispatch in the control room** (`emergency.py`, `ControlRoom`): nearest guard post, plus the nearest medical post
  for medical and fall; the family's parent tag is told to buzz when a child calls; a parent tag's call while its child is
  away is read as a lost child and guards go to the child; escalation after 60 s to the next posts and then the supervisor;
  acknowledgement sends "help is coming" to the band. New events DISPATCH, NOTIFY_PARENT, ESCALATE, ACK, CLOSED and
  new wake commands NOTIFY_PARENT and HELP_COMING.
- **A response-time study** (`simulate_response`, `results/emergency.csv`, a new figure): the radio is under a second of
  the wait; walking is most of it, so the spacing of guard and medical posts decides how fast help comes.
- White paper revision 4 and the book gain a section on emergencies; the website has a hold-to-call button and a live
  dispatch map; the explorer shows the sealed kind; the story and the guide explain it.

## 2026.11-r3.4: the journal, and more to see

- **Journal:** two new documents in `journal/`, written from templates with every number filled from
  `generated/numbers.json`. [The story](journal/STORY.md) tells the whole design as a story a child can follow;
  [the guide](journal/GUIDE.md) explains it formally in plain language, part by part, with a results table, what is
  not known, and a glossary. Both are also web pages (`docs/story.html`, `docs/guide.html`); the story carries the
  site's six illustrations.
- **Website:** four new visuals. An illustrated story strip of one separation; an elevation profile of the route
  drawn from `data/poles.csv`, with each pole lighting as a band climbs; a side-by-side view of what a stranger hears
  and what the control room resolves, computed with real AES-CMAC; an interactive 512-bit Bloom filter using the
  firmware's hashes; and an SOS timeline.
- **Explorer:** restyled to match the site, with a 96-slot day dial for the frame, eight LoRa channels drawn as
  lanes where overlapping frames turn red, a coin cell and a voltage scale for the cold buzzer, and a top view of
  the track for the range.
- Nothing in the model, the results or the papers changed.

## 2026.11-r3.3: fourth review and a new website

Changes made in response to a fourth review ([review](review/fourth-review.md),
[response](review/RESPONSE.md#fourth-review)).

- **SOS timing:** every forwarding pole, a lone one included, waits before forwarding, in the simulation and in the
  end-to-end walk, and the headline SOS figures include the wait. The wait is shortened from 0–500 ms to 0–200 ms:
  with one pole, 500 ms cut the share within 4 s from about 90% to 84%, because a repeat after a lost first
  attempt then lands just past 4 s. 200 ms costs about one point there and still keeps copies from several poles
  apart.
- **Wake tokens:** the server's record of a band's slot never moves backwards, so a replayed old frame cannot
  misdirect a token.
- **Server:** a new `SOS_FLOOD` event when a pole reports five forged SOS frames within a minute.
- **Website:** the homepage was rebuilt. It has a night-sky hero with the route as a glowing thread and wristbands
  flowing along it, an illustrative control-room log, illustrated problem cards, an animated data path, a cutaway of
  the split-antenna pole, an interactive range chart against the coverage criterion, animated loss charts, an audit
  donut and a timeline of the four review rounds. Every result is still written from the result files; the
  animations are labelled as illustrations.


## 2026.11-r3.2: third review, every finding addressed

Changes made in response to a third review that read the code, the white paper and the book line by line
([review](review/third-review-full-audit.md), [response](review/RESPONSE.md#third-review)). The frame is unchanged
(protocol version 5). The pole's SOS memory, the server's wake tokens and the Bloom probe rule changed, so C, Python and
the browser demo were updated together.

### Defects fixed (each has a regression test)
- **Pole:** an SOS is remembered by pseudonym and MIC, so a forgery that copies a band's pseudonym can no longer block
  the band's genuine SOS for 90 s (`edge.py`, `rs_core.c`).
- **Server:** wake tokens go to the slot of the band's latest report and the next one; before, about half were
  rejected (`Registry.current_slots`).
- **Server:** no crash when a family member has never been located. A child beside either parent is not separated.
- **Server:** a location is stale once its pole's heartbeat no longer lists the band, and no separation is flagged
  on it.
- **Server:** tuple status is marked unverified (`Result.verified`) and never acted on.
- **Bloom filter:** the second hash is forced odd, so the three probes always differ (Python, C, site demo).
- **Pole sketch:** SOS has its own queue, served first, and is sent after a random 0 to 500 ms wait.

### Models
- Coded PHY scanner cost: following AuxPtr, and collisions on secondary channels (`kinematics.crowd_clear`).
- SOS copies from several poles can collide with each other; there is a forwarding wait (`simulate_sos(jitter_s=…)`).
- LoRa capture needs the stronger frame to start early (`capture_lock_symbols`, ASSUMED).
- The capacity model counts the arrivals that pseudonym rotation causes.
- New coverage table: which PHY reaches one pole, or two, at each exponent (`results/coverage.csv`).
- Four new parameters: `aux_offset_ms`, `ble_secondary_channels`, `capture_lock_symbols`, `sos_forward_jitter_s`.

### Papers
- Corrected claims about replay, unauthenticated tuple status, the coverage criterion and Coded vs 1M PHY,
  multi-pole SOS, capture, EV capture, wake-token latency, false separations (with intervals), the slot window, and
  personal data.
- Site facts sourced or labelled as assumptions; OMAC cited for the PRF claim.
- Audit A26 is now open. The book's typed results are now generated.

## 2026.11-r3.1: second review, items 3 to 6

Changes made in response to a second pre-submission review of revision 3
([review](review/second-review-WP01-rev3.md), [response](review/RESPONSE.md#second-review)). The protocol is
unchanged (still version 5).

### Papers
- Title shortened to 14 words. Contributions trimmed to what the paper shows works. The tether and wake token are
  described but no longer claimed.
- Funding, competing-interests and availability statement: no funding, no competing interests.
- "Why the sealing is safe": the sealed status is an SIV-style deterministic authenticated encryption (Rogaway and
  Shrimpton 2006; RFC 5297), with a 16-bit nonce-collision bound of q(q−1)/2^17. Argued, not proven.
- New section "What the control room knows": location error, staleness, unseen streaks, time to notice a separation,
  and false separation alarms.
- Capacity results now include LoRa capture. Limitations are updated.

### Studies
- `capture.py`: LoRa capture with a 6 dB threshold and log-normal power spread, in closed form and checked by Monte
  Carlo. Six-cell planned loss falls from 36.7% to 17.4%. Output: `results/capture.csv`.
- `locate.py`: location error and age over 4,000 walks in six radio scenarios (`results/locate.csv`). Separation
  delay and false alarms over 100 full-stack family walks at confirmation delays of 0, 30 and 60 s
  (`results/separation.csv`).
- `protocol.nonce_collision_bound()`.
- Three new ASSUMED parameters: capture threshold, receive spread and far-cell offset.

### Server
- `ControlRoom.separation_confirm_s`: flag a separation only after it has lasted this long. Without it there are
  0.7 false alarms per family-hour; at 30 s (recommended) there are 4 in 100 walks against 14.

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
