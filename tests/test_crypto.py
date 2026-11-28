"""The signed advertisement: RFC and FIPS vectors, frame layout, and what must be rejected."""
import pytest

from rakshasutra import protocol as pr
from rakshasutra.cmac import aes128_encrypt_block, aes_cmac

K = bytes.fromhex("2b7e151628aed2a6abf7158809cf4f3c")
M = bytes.fromhex("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e51"
                  "30c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710")
TAG = bytes.fromhex("000102030405060708090a0b0c0d0e0f")


def test_aes128_fips197_vector():
    out = aes128_encrypt_block(TAG, bytes.fromhex("00112233445566778899aabbccddeeff"))
    assert out.hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"


@pytest.mark.parametrize("length,expected", [
    (0, "bb1d6929e95937287fa37d129b756746"), (16, "070a16b46b4d4144f79bdd9dd04a287c"),
    (40, "dfa66747de9ae63030ca32611497c827"), (64, "51f0bebf7e3b9d92fc49741779363cfe")])
def test_aes_cmac_rfc4493_vectors(length, expected):
    assert aes_cmac(K, M[:length]).hex() == expected


def test_cmac_matches_an_independent_library():
    crypto = pytest.importorskip("cryptography.hazmat.primitives.cmac")
    from cryptography.hazmat.primitives.ciphers import algorithms
    for n in (0, 1, 3, 9, 15, 16, 17, 31, 32, 33, 100):
        c = crypto.CMAC(algorithms.AES(K))
        c.update(M[:n] if n <= len(M) else M + M[:n - len(M)])
        assert c.finalize() == aes_cmac(K, M[:n] if n <= len(M) else M + M[:n - len(M)])


def test_frame_layout_matches_table_3():
    raw = pr.build_frame(TAG, counter=0x1234, flags=pr.F_SOS, battery_volts=3.0)
    assert len(raw) == 15
    assert raw[0:2] == bytes([0x5A, 0xFF])          # Company_ID 0xFF5A, low byte first
    assert raw[2] == 0x15                          # version 5, SOS bit in clear for the pole
    assert raw[3:7] == aes_cmac(TAG, bytes([0x01, 0x34, 0x12]))[:4]
    nonce = aes_cmac(TAG, bytes([0x07, 0x34, 0x12, 0x01, 150]))[:2]
    assert raw[7:9] == nonce
    ks = aes_cmac(TAG, bytes([0x06, 0x34, 0x12]) + nonce)[:2]
    assert raw[9] ^ ks[0] == 0x01 and raw[10] ^ ks[1] == 150   # sealed: SOS, band; 3.00 V in 20 mV steps
    assert raw[11:15] == aes_cmac(TAG, bytes([0x04, 0x34, 0x12]) + raw[2:11])[:4]
    assert raw.hex() == pr.build_frame(TAG, 0x1234, pr.F_SOS, 3.0).hex()


def test_known_frame_is_pinned():
    assert pr.build_frame(TAG, 17, pr.F_SOS, 3.0).hex() == "5aff153c34fdc989b1e999c0757f7b"
    assert pr.mac_address(TAG, 17).hex() == "141b8a54a8dc"
    assert pr.wake_token(TAG, 17).hex() == "17e0549f0198043e"


def test_role_and_status_are_only_readable_with_the_key():
    parent = pr.build_frame(TAG, 5, role=pr.ROLE_PARENT)
    assert pr.open_frame(TAG, parent, 5).role == 1
    assert pr.open_frame(TAG, pr.build_frame(TAG, 5), 5).role == 0
    o = pr.open_frame(TAG, pr.build_frame(TAG, 5, flags=pr.F_TETHER_LOST | pr.F_LOW_BATTERY, battery_volts=2.9), 5)
    assert o.flags == pr.F_TETHER_LOST | pr.F_LOW_BATTERY and o.battery_code == 145


def test_verify_accepts_own_frame_and_rejects_any_changed_bit():
    raw = pr.build_frame(TAG, 77, flags=0, battery_volts=2.9)
    assert pr.verify_frame(TAG, raw, 77)
    for byte in range(2, 15):
        for bit in range(8):
            bad = bytearray(raw)
            bad[byte] ^= 1 << bit
            assert not pr.verify_frame(TAG, bytes(bad), 77), (byte, bit)


def test_verify_rejects_another_key_another_slot_and_wrong_lengths():
    raw = pr.build_frame(TAG, 77)
    assert not pr.verify_frame(K, raw, 77)
    assert not pr.verify_frame(TAG, raw, 78)
    assert not pr.verify_frame(TAG, raw[:-1], 77)
    assert not pr.verify_frame(TAG, raw + bytes(1), 77)


def test_pseudonym_and_address_change_every_slot():
    ids = {pr.rolling_id(TAG, c) for c in range(2000)}
    macs = {pr.mac_address(TAG, c) for c in range(2000)}
    assert len(ids) == 2000 and len(macs) == 2000
    assert all(m[0] & 0xC0 == 0x00 for m in macs)   # non-resolvable private address


# ---- what a listener without the key can and cannot learn (white paper, Section 4.5)

def test_no_counter_on_air_and_pairing_recovers_it():
    """Revision 2 sent the slot counter in clear, which linked a band's pseudonyms across slots."""
    for c in (0, 17, 4117, 40000, 65535):
        a, b = pr.build_frame(TAG, c), pr.build_frame(TAG, (c + 1) & 0xFFFF)
        for le in ((c & 0xFFFF).to_bytes(2, "little"), ((c + 1) & 0xFFFF).to_bytes(2, "little")):
            assert le not in a[2:] or le not in b[2:]  # no field that steps by one from slot to slot
        assert pr.find_counter(TAG, a) == c          # the server finds the slot from one frame, with the key
    assert pr.find_counter(K, pr.build_frame(TAG, 17)) is None


def test_consecutive_slots_share_no_field():
    a, b = pr.parse_frame(pr.build_frame(TAG, 4117)), pr.parse_frame(pr.build_frame(TAG, 4118))
    assert a.rolling_id != b.rolling_id and a.nonce != b.nonce and a.sealed != b.sealed and a.mic != b.mic


def test_tether_lost_flag_is_not_visible_to_a_listener():
    """Revision 2 sent 'tether lost' as a clear bit: a stranger could pick out a separated child."""
    import random
    rng = random.Random(7)
    for _ in range(200):
        key, c = rng.randbytes(16), rng.randrange(65536)
        calm, lost = pr.build_frame(key, c), pr.build_frame(key, c, flags=pr.F_TETHER_LOST)
        assert calm[2] == lost[2] and calm[3:7] == lost[3:7]  # header and pseudonym do not change
        assert calm[7:9] != lost[7:9]                           # a fresh nonce, so a fresh keystream
    # the bit that would carry the flag is about as often 1 as 0 across bands, whatever the flag is
    ones = sum(pr.build_frame(rng.randbytes(16), 9, flags=pr.F_TETHER_LOST)[9] >> 1 & 1 for _ in range(2000))
    assert abs(ones / 2000 - 0.5) < 0.05


def test_only_the_sos_bit_is_in_clear():
    assert pr.parse_frame(pr.build_frame(TAG, 3, flags=pr.F_SOS)).sos
    for flags in (0, pr.F_TETHER_LOST, pr.F_BUZZER, pr.F_LOW_BATTERY):
        assert not pr.parse_frame(pr.build_frame(TAG, 3, flags=flags)).sos


def test_sos_header_bit_must_agree_with_the_sealed_status():
    raw = bytearray(pr.build_frame(TAG, 9))
    raw[2] |= pr.HEADER_SOS
    raw[11:15] = pr.mic(TAG, 9, bytes(raw[2:11]))     # even with a valid MIC (only the key holder can make one)
    assert pr.open_frame(TAG, bytes(raw), 9) is None


def test_pseudonym_bits_look_uniform():
    ones = sum(bin(int.from_bytes(pr.rolling_id(TAG, c), "big")).count("1") for c in range(4000))
    assert abs(ones / (4000 * 32) - 0.5) < 0.01


def test_tag_keys_differ_per_wearable():
    master, salt = bytes(range(16)), b"salt"
    keys = {pr.derive_tag_key(master, f"band-{i}".encode(), salt) for i in range(500)}
    assert len(keys) == 500


def test_wake_token_is_bound_to_key_slot_and_command():
    t = pr.wake_token(TAG, 9, pr.CMD_FIND)
    assert len(t) == 8 and t[:4] == pr.token_id(TAG, 9)
    assert t[:4] != pr.rolling_id(TAG, 9)             # a broadcast token does not point at the band
    assert pr.verify_wake_token(TAG, 9, t)
    assert not pr.verify_wake_token(TAG, 10, t)       # replayed in a later slot
    assert not pr.verify_wake_token(K, 9, t)
    forged = t[:4] + bytes([pr.CMD_SEPARATION]) + t[5:]
    assert not pr.verify_wake_token(TAG, 9, forged)


def test_tether_table_covers_24_hours():
    table = pr.tether_table(TAG, 65530)
    assert len(table) == 96 and len(b"".join(table)) == 384
    assert table[10] == pr.rolling_id(TAG, 4)         # the counter wraps at 65536
