#include "band.h"

static void signal_alarm(rs_band *b, uint32_t now, uint8_t kind) {
    if (!b->alarming || kind) b->kind = kind;
    b->alarming = 1;
    b->alarm_at = now;
}

void rs_sample(rs_band *b, uint32_t now, int down, unsigned mg) {
    uint32_t age = now - b->impact_at;
    if (b->alarming && now - b->alarm_at >= 20000u) b->alarming = 0;
    if (b->armed && now - b->released_at > 3000u) b->armed = 0;
    if (down && !b->pressed) {
        b->pressed = 1;
        b->down_at = now;
        b->second = b->armed;
        b->fall = 0;
    }
    if (b->pressed && !b->held && now - b->down_at >= 2000u) {
        b->held = 1;
        signal_alarm(b, now, b->second ? 1 : 0);
    }
    if (b->pressed && !down) {
        if (b->held) {
            b->armed = !b->second;
            b->released_at = now;
        }
        b->pressed = b->held = 0;
    }
    if (down || b->alarming) return;
    if (mg >= 2500u) {
        b->fall = 1;
        b->impact_at = now;
    } else if (b->fall && age >= 500u) {
        if (mg < 850u || mg > 1150u) b->fall = 0;
        else if (age >= 30500u) {
            signal_alarm(b, now, 2);
            b->fall = 0;
        } else if (age >= 10500u) b->fall = 2; /* request haptic warning */
    }
}

unsigned rs_advertise(const rs_band *b, const uint8_t key[16], uint16_t slot, uint8_t role,
                      uint8_t battery, uint8_t frame[RS_FRAME_LEN]) {
    rs_build_emergency(key, slot, b->alarming ? RS_F_SOS : 0, battery, role,
                       b->alarming ? b->kind : 0, frame);
    return b->alarming ? 200u : 800u;
}

uint8_t rs_feedback(const uint8_t key[16], uint16_t slot, const uint8_t token[8]) {
    uint8_t expected[8], diff = 0;
    int i;
    if (token[4] < 1 || token[4] > 4) return 0;
    rs_wake_token(key, slot, token[4], expected);
    for (i = 0; i < 8; ++i) diff |= (uint8_t)(expected[i] ^ token[i]);
    return diff ? 0 : token[4];
}
