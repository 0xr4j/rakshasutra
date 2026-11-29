"""The signed, pseudonymous BLE advertisement (white paper, Section 4).

Protocol version 5 (white paper revision 3). Byte layout of the 15-byte manufacturer-specific
payload (Table 3):

    0-1   Company_ID   0xFF5A, sent low byte first as BLE does (5A FF)
    2     Header       bits 0-3 protocol version (5); bit 4 SOS pressed; bits 5-7 zero
    3-6   Rolling_ID   first 4 bytes of AES-CMAC(K_u, 0x01 || c)
    7-8   Nonce        first 2 bytes of AES-CMAC(K_u, 0x07 || c || status || battery)
    9-10  Sealed       (status, battery) XOR the first 2 bytes of AES-CMAC(K_u, 0x06 || c || nonce)
    11-14 MIC          first 4 bytes of AES-CMAC(K_u, 0x04 || c || bytes 2..10)

    status: bit0 SOS, bit1 tether lost, bit2 buzzer/LED on, bit3 low battery, bit4 role (1 parent tag),
            bits 5-6 kind of emergency (0 help, 1 medical, 2 fall; see emergency.py), bit 7 zero
    battery: supply voltage in 20 mV steps

What changed from version 4 (revision 2), and why:

* The 16-bit slot counter c is no longer sent. A counter that steps by exactly one every
  15 minutes, and differs from band to band, let anyone link a band's pseudonyms across
  slots. The server already tracks the expected slot of every band (Eq. 6), so it only
  needs c inside the CMAC inputs, never on air. At pairing the server recovers c from one
  frame by trying all 65,536 slots (find_counter).
* Status flags, role and battery are sealed. In version 4 the "tether lost" bit was readable
  by any phone, which told a stranger that this band belonged to a child who had just lost
  their guardian. Only the SOS bit stays in clear, in the header, because a pole holds no
  key and must recognise an SOS to forward it at once.
* The nonce is synthetic: a keyed function of the slot and of what is sealed. Two frames
  with the same content are identical (as within one slot they already were), and any
  change of status or battery draws a fresh, unpredictable keystream, so a change of
  one flag does not show up as a change of one known bit.
* Wake tokens are addressed by a separate pseudonym (0x05), so a token broadcast by the
  poles does not point at the band's own advertisements.
* The radio address is a non-resolvable private address (two top bits 00), which is the
  Bluetooth address type meant to change while the device runs.

Encodings fixed here: truncation keeps the leading bytes of the CMAC (RFC 4493 convention),
and the counter enters every CMAC input as two little-endian bytes.
"""
from __future__ import annotations

from dataclasses import dataclass

from .cmac import _dbl, aes128_encrypt_block, aes_cmac

COMPANY_ID = 0xFF5A
PROTOCOL_VERSION = 0x5
HEADER_SOS = 0x10
SLOT_SECONDS = 900
FRAME_LEN = 15
ROLE_BAND, ROLE_PARENT = 0, 1
F_SOS, F_TETHER_LOST, F_BUZZER, F_LOW_BATTERY = 0x01, 0x02, 0x04, 0x08
F_ROLE_PARENT = 0x10
ADV_INTERVAL_S = 0.8
ADV_INTERVAL_SOS_S = 0.2
WAKE_TOKEN_LEN = 8
CMD_FIND, CMD_SEPARATION, CMD_NOTIFY_PARENT, CMD_HELP_COMING = 0x01, 0x02, 0x03, 0x04
D_ROLLING, D_ADDRESS, D_TOKEN_TAG, D_MIC, D_TOKEN_ID, D_SEAL, D_NONCE = 1, 2, 3, 4, 5, 6, 7


def _c16(counter: int) -> bytes:
    return (counter & 0xFFFF).to_bytes(2, "little")


def derive_tag_key(master_key: bytes, uid: bytes, system_salt: bytes) -> bytes:
    """Eq. 3: K_u = AES-CMAC(K_master, UID_u || Salt_system)."""
    return aes_cmac(master_key, uid + system_salt)


def rolling_id(tag_key: bytes, counter: int) -> bytes:
    """Eq. 4: the 32-bit pseudonym for one 15-minute slot."""
    return aes_cmac(tag_key, bytes([D_ROLLING]) + _c16(counter))[:4]


def mac_address(tag_key: bytes, counter: int) -> bytes:
    """Eq. 5: a BLE non-resolvable private address for the slot.

    46 bits come from the CMAC; the two most significant bits are cleared, which is what
    marks a non-resolvable private address. Returned most significant byte first.
    """
    raw = bytearray(aes_cmac(tag_key, bytes([D_ADDRESS]) + _c16(counter))[:6])
    raw[0] &= 0x3F
    return bytes(raw)


def token_id(tag_key: bytes, counter: int) -> bytes:
    """The pseudonym a wake token is addressed to. Unrelated to the advertised Rolling_ID."""
    return aes_cmac(tag_key, bytes([D_TOKEN_ID]) + _c16(counter))[:4]


def encode_battery(volts: float) -> int:
    return max(0, min(255, round(volts / 0.02)))


def _status(flags: int, role: int, emergency: int = 0) -> int:
    return (flags & 0x0F) | (F_ROLE_PARENT if role & 1 else 0) | ((emergency & 0x03) << 5)


def nonce(tag_key: bytes, counter: int, status: int, battery_code: int) -> bytes:
    """Synthetic nonce: changes whenever what is sealed changes, unpredictable without the key."""
    return aes_cmac(tag_key, bytes([D_NONCE]) + _c16(counter) + bytes([status & 0xFF, battery_code & 0xFF]))[:2]


def keystream(tag_key: bytes, counter: int, nonce_bytes: bytes) -> bytes:
    return aes_cmac(tag_key, bytes([D_SEAL]) + _c16(counter) + bytes(nonce_bytes))[:2]


def mic(tag_key: bytes, counter: int, body: bytes) -> bytes:
    """MIC over bytes 2..10, bound to the slot counter that is no longer sent."""
    return aes_cmac(tag_key, bytes([D_MIC]) + _c16(counter) + bytes(body))[:4]


@dataclass(frozen=True)
class Frame:
    """What anyone can read from a frame, without a key."""
    version: int
    sos: bool
    rolling_id: bytes
    nonce: bytes
    sealed: bytes
    mic: bytes
    raw: bytes


@dataclass(frozen=True)
class Opened:
    """What the key holder reads from a frame."""
    counter: int
    flags: int
    role: int
    battery_code: int
    emergency: int = 0

    @property
    def battery_volts(self) -> float:
        return self.battery_code * 0.02

    @property
    def sos(self) -> bool:
        return bool(self.flags & F_SOS)


def build_frame(tag_key: bytes, counter: int, flags: int = 0, battery_volts: float = 3.0,
                role: int = ROLE_BAND, emergency: int = 0) -> bytes:
    """The 15 bytes a wearable broadcasts in slot `counter`. `emergency` (sealed) says what kind an SOS is."""
    st, bc = _status(flags, role, emergency), encode_battery(battery_volts)
    n = nonce(tag_key, counter, st, bc)
    ks = keystream(tag_key, counter, n)
    header = PROTOCOL_VERSION | (HEADER_SOS if flags & F_SOS else 0)
    body = bytes([header]) + rolling_id(tag_key, counter) + n + bytes([st ^ ks[0], bc ^ ks[1]])
    return COMPANY_ID.to_bytes(2, "little") + body + mic(tag_key, counter, body)


def parse_frame(raw: bytes) -> Frame:
    """Split a 15-byte payload into its public fields. Raises ValueError if it is not a Rakshasutra frame."""
    if len(raw) != FRAME_LEN:
        raise ValueError(f"frame must be {FRAME_LEN} bytes, got {len(raw)}")
    if int.from_bytes(raw[0:2], "little") != COMPANY_ID:
        raise ValueError("wrong Company_ID")
    if raw[2] & 0x0F != PROTOCOL_VERSION:
        raise ValueError("unknown protocol version")
    return Frame(version=raw[2] & 0x0F, sos=bool(raw[2] & HEADER_SOS), rolling_id=bytes(raw[3:7]),
                 nonce=bytes(raw[7:9]), sealed=bytes(raw[9:11]), mic=bytes(raw[11:15]), raw=bytes(raw))


def open_status(tag_key: bytes, counter: int, nonce_bytes: bytes, sealed_status: int) -> int:
    """Recover the status byte (flags and role) from its sealed form, as the server does for arrival tuples."""
    return sealed_status ^ keystream(tag_key, counter, nonce_bytes)[0]


def verify_frame(tag_key: bytes, raw: bytes, counter: int) -> bool:
    """True if pseudonym, MIC and the sealed content all check out for this key and slot."""
    return open_frame(tag_key, raw, counter) is not None


def open_frame(tag_key: bytes, raw: bytes, counter: int) -> Opened | None:
    """Verify a frame for one slot and unseal it. None if anything does not check out."""
    try:
        f = parse_frame(raw)
    except ValueError:
        return None
    if f.rolling_id != rolling_id(tag_key, counter) or f.mic != mic(tag_key, counter, raw[2:11]):
        return None
    ks = keystream(tag_key, counter, f.nonce)
    st, bc = f.sealed[0] ^ ks[0], f.sealed[1] ^ ks[1]
    if nonce(tag_key, counter, st, bc) != f.nonce or bool(st & F_SOS) != f.sos:
        return None
    if st & 0x80 or (st >> 5) & 0x03 == 3:          # bit 7 and emergency kind 3 are never sent by a band
        return None
    return Opened(counter=counter, flags=st & 0x0F, role=1 if st & F_ROLE_PARENT else 0, battery_code=bc,
                  emergency=(st >> 5) & 0x03)


def _all_rolling_ids(tag_key: bytes):
    """Rolling_ID for every one of the 65,536 slots, fast if the `cryptography` package is installed."""
    k2 = _dbl(_dbl(aes128_encrypt_block(tag_key, bytes(16))))
    blocks = bytearray()
    for c in range(65536):
        m = bytes([D_ROLLING, c & 0xFF, c >> 8, 0x80]) + bytes(12)
        blocks += bytes(a ^ b for a, b in zip(m, k2))
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    except ImportError:                                   # pragma: no cover - the slow, dependency-free path
        for c in range(65536):
            yield c, aes128_encrypt_block(tag_key, bytes(blocks[16 * c:16 * c + 16]))[:4]
        return
    enc = Cipher(algorithms.AES(tag_key), modes.ECB()).encryptor()
    out = enc.update(bytes(blocks)) + enc.finalize()
    for c in range(65536):
        yield c, out[16 * c:16 * c + 4]


def find_counter(tag_key: bytes, raw: bytes) -> int | None:
    """Pairing: recover the slot counter of a frame by trying every slot, then verify the MIC.

    The registration pad hears one frame and the server, which holds K_u, finds c_init. No
    counter needs to be on air for this, and nothing is written to the wearable.
    """
    try:
        rid = parse_frame(raw).rolling_id
    except ValueError:
        return None
    for c, r in _all_rolling_ids(tag_key):
        if r == rid and verify_frame(tag_key, raw, c):
            return c
    return None


def wake_token(tag_key: bytes, counter: int, command: int = CMD_FIND) -> bytes:
    """The 8-byte Find-Mode wake token a pole broadcasts to one wearable.

    Layout: token_id (4) || command (1) || first 3 bytes of AES-CMAC(K_u, 0x03 || c || command).
    The token is addressed by token_id, not by the band's advertised Rolling_ID, so a
    listener cannot match a broadcast token to the band it is looking for.
    """
    tag = aes_cmac(tag_key, bytes([D_TOKEN_TAG]) + _c16(counter) + bytes([command]))[:3]
    return token_id(tag_key, counter) + bytes([command]) + tag


def verify_wake_token(tag_key: bytes, counter: int, token: bytes) -> bool:
    """What the wearable checks before it sounds its buzzer. Accepts the current slot only."""
    return len(token) == WAKE_TOKEN_LEN and token == wake_token(tag_key, counter, token[4])


def nonce_collision_bound(distinct_contents: int) -> float:
    """Chance that two different sealed contents in one slot get the same 16-bit synthetic nonce, and so the same
    keystream (birthday bound). Only then does a listener learn anything about the status: the XOR of the two."""
    q = distinct_contents
    return q * (q - 1) / 2 / 2 ** 16


def tether_table(tag_key: bytes, start_counter: int, slots: int = 96) -> list[bytes]:
    """The child band's next pseudonyms, written into the parent tag at pairing (96 slots = 24 h)."""
    return [rolling_id(tag_key, (start_counter + k) & 0xFFFF) for k in range(slots)]
