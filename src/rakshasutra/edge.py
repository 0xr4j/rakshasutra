"""The pole's edge filter (white paper, Algorithm 2).

A pole hears every advertisement in range, several per second per wearable. This state
machine decides what little of that is worth LoRa airtime:

* an SOS frame is forwarded at once, whole, with one byte of signal strength appended so
  the server can tell which pole is nearest. Each distinct frame (pseudonym and MIC) goes
  once in 90 s, so a forged frame that copies a band's public pseudonym cannot shadow the
  band's genuine SOS, whose MIC differs. At most 10 a minute go from pseudonyms this pole
  was already hearing and a separate 10 from pseudonyms it had not heard, so a flood of
  invented pseudonyms cannot use up the budget of a real wearable standing near the pole.
  A pole holds no key, so a sustained flood of forged frames that copy heard pseudonyms
  can still exhaust the first budget; the server counts forgeries per pole and reports
  the attack;
* a wearable is reported once when it arrives, in chunks of at most 25 every 15 s, as an
  8-byte tuple: pseudonym (4), nonce (2), sealed status (1), RSSI (1);
* a wearable not heard for 90 s is reported as departed;
* every 60 s one 64-byte Bloom filter says who is still here.

The same logic is implemented in C in firmware/rakshasutra_pole/rs_core.c and the two
are compared byte for byte in tests/test_firmware.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .bloom import BloomFilter
from .params import P
from .protocol import COMPANY_ID, FRAME_LEN, HEADER_SOS, PROTOCOL_VERSION

FPORT_ARRIVALS, FPORT_DEPARTURES, FPORT_HEARTBEAT, FPORT_SOS = 1, 2, 3, 10
FPORT_SIGNED = 4          # signed sightings: each carries the frame's own MIC, so the server can verify it


@dataclass
class Uplink:
    fport: int
    payload: bytes
    confirmed: bool = False


@dataclass
class _Entry:
    rssi: float
    hits: int
    last_seen: float
    nonce: bytes
    sealed: int
    reported: bool = False
    body: bytes = b""


def encode_rssi(rssi_dbm: float) -> int:
    """RSSI as one byte: the magnitude in dB, clamped to 0..255 (so -72.4 dBm is sent as 72)."""
    return max(0, min(255, int(math.floor(-rssi_dbm + 0.5))))


@dataclass
class PoleEdgeFilter:
    hits_required: int = 1
    rssi_gate_dbm: float = P["rssi_gate_track_dbm"]
    table_size: int = P["active_table"]
    table: dict = field(default_factory=dict)          # rolling_id -> _Entry
    arrivals: list = field(default_factory=list)       # 8-byte tuples waiting for the next flush
    departures: list = field(default_factory=list)     # 4-byte pseudonyms waiting for the next flush
    sos_times: list = field(default_factory=list)       # SOS forwarded for pseudonyms not yet in the table
    sos_times_known: list = field(default_factory=list)  # SOS forwarded for pseudonyms the pole was already hearing
    sos_seen: dict = field(default_factory=dict)       # rolling_id + MIC -> time forwarded (not repeated for 90 s)
    dropped_full: int = 0
    # Signed sightings: report frame bytes 2-14 (header, pseudonym, nonce, both sealed bytes, MIC) and the RSSI, 14 at
    # a time on FPort 4, instead of 8-byte unsigned tuples. The server then verifies every sighting, so a forged or
    # bit-flipped one is dropped. A genuine frame replayed within its slot still verifies; the speed check remains.
    signed: bool = False

    def on_advertisement(self, payload: bytes, rssi_dbm: float, now: float) -> Uplink | None:
        """Feed one received advertisement. Returns an SOS uplink if one must go out now."""
        if (len(payload) != FRAME_LEN or int.from_bytes(payload[0:2], "little") != COMPANY_ID
                or payload[2] & 0x0F != PROTOCOL_VERSION):
            return None
        # A pole holds no key: it reads only the SOS bit, the pseudonym and the sealed bytes as they are.
        rid, nonce, sealed = bytes(payload[3:7]), bytes(payload[7:9]), payload[9]
        body = bytes(payload[2:15])
        out = None
        if payload[2] & HEADER_SOS:
            known = rid in self.table
            budget = [t for t in (self.sos_times_known if known else self.sos_times) if now - t < 60.0]
            if known:
                self.sos_times_known = budget
            else:
                self.sos_times = budget
            ident = rid + bytes(payload[11:15])           # pseudonym and MIC: a forgery cannot match a genuine frame
            fresh = now - self.sos_seen.get(ident, -1e18) >= P["depart_timeout_s"]
            if len(budget) < P["sos_per_minute"] and fresh:
                budget.append(now)
                self.sos_seen[ident] = now
                out = Uplink(FPORT_SOS, bytes(payload) + bytes([encode_rssi(rssi_dbm)]), confirmed=True)
        if rssi_dbm < self.rssi_gate_dbm:
            return out
        e = self.table.get(rid)
        if e is None:
            if len(self.table) >= self.table_size:
                self.dropped_full += 1
                return out
            e = self.table[rid] = _Entry(rssi=rssi_dbm, hits=0, last_seen=now, nonce=nonce, sealed=sealed)
            e.body = body
        else:
            e.rssi = 0.75 * e.rssi + 0.25 * rssi_dbm
        e.hits += 1
        e.last_seen, e.nonce, e.sealed, e.body = now, nonce, sealed, body
        if not e.reported and e.hits >= self.hits_required:
            self.arrivals.append(body + bytes([encode_rssi(e.rssi)]) if self.signed
                                 else rid + nonce + bytes([sealed, encode_rssi(e.rssi)]))
            e.reported = True
        return out

    def flush(self, now: float) -> list[Uplink]:
        """Every 15 s: age out departed wearables, then send arrivals and departures."""
        for rid in sorted(r for r, e in self.table.items() if now - e.last_seen > P["depart_timeout_s"]):
            if self.table.pop(rid).reported:
                self.departures.append(rid)                # departures go out in pseudonym order
        self.sos_seen = {r: t for r, t in self.sos_seen.items() if now - t < P["depart_timeout_s"]}
        out, chunk, per = [], int(P["signed_chunk_tags" if self.signed else "chunk_tags"]), int(P["departure_ids_per_frame"])
        for i in range(0, len(self.arrivals), chunk):
            out.append(Uplink(FPORT_SIGNED if self.signed else FPORT_ARRIVALS, b"".join(self.arrivals[i:i + chunk])))
        for i in range(0, len(self.departures), per):
            out.append(Uplink(FPORT_DEPARTURES, b"".join(self.departures[i:i + per])))
        self.arrivals, self.departures = [], []
        return out

    def heartbeat(self) -> Uplink | None:
        """Every 60 s: a 64-byte Bloom filter of every wearable already reported as arrived."""
        bloom, active = BloomFilter(), 0
        for rid, e in self.table.items():
            if e.reported:
                bloom.add(rid)
                active += 1
        return Uplink(FPORT_HEARTBEAT, bytes(bloom)) if active else None


def decode_signed(payload: bytes) -> list[dict]:
    """Split an FPort 4 payload into whole frames (rebuilt with the company identifier) and their RSSI."""
    n = int(P["signed_tuple_bytes"])
    if len(payload) % n:
        raise ValueError(f"a signed payload is a whole number of {n}-byte sightings")
    return [dict(frame=COMPANY_ID.to_bytes(2, "little") + bytes(payload[i:i + 13]), rssi_dbm=-payload[i + 13])
            for i in range(0, len(payload), n)]


def decode_arrivals(payload: bytes) -> list[dict]:
    """Split an FPort 1 payload back into (rolling_id, nonce, sealed status, rssi_dbm) tuples."""
    if len(payload) % 8:
        raise ValueError("an arrival payload is a whole number of 8-byte tuples")
    return [dict(rolling_id=bytes(payload[i:i + 4]), nonce=bytes(payload[i + 4:i + 6]), sealed=payload[i + 6],
                 rssi_dbm=-payload[i + 7]) for i in range(0, len(payload), 8)]
