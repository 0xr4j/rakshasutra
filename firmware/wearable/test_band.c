#include "band.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    rs_band b = {0};
    uint8_t key[16] = {0}, frame[15], token[8];
    unsigned t, i;
    rs_sample(&b, 0, 1, 1000);
    rs_sample(&b, 1999, 1, 1000);
    assert(!b.alarming);
    rs_sample(&b, 2000, 0, 1000);
    assert(b.alarming && b.kind == 0);
    rs_sample(&b, 3000, 1, 1000);
    rs_sample(&b, 5000, 0, 1000);
    assert(b.kind == 1 && rs_advertise(&b, key, 17, 0, 150, frame) == 200);
    for (i = 0; i < 15; ++i) printf("%02x", frame[i]);
    puts("");
    rs_sample(&b, 25000, 0, 1000);
    assert(rs_advertise(&b, key, 17, 0, 150, frame) == 800);
    rs_sample(&b, 26000, 0, 3000);
    for (t = 26100; t <= 36500; t += 100) rs_sample(&b, t, 0, 1000);
    assert(b.fall == 2);
    rs_sample(&b, 36600, 1, 1000);
    rs_sample(&b, 36700, 0, 1000);
    assert(!b.alarming && !b.fall);
    rs_sample(&b, 38000, 0, 3000);
    for (t = 38100; t <= 68500; t += 100) rs_sample(&b, t, 0, 1000);
    assert(b.alarming && b.kind == 2);
    rs_advertise(&b, key, 17, 0, 150, frame);
    for (i = 0; i < 15; ++i) printf("%02x", frame[i]);
    puts("");
    rs_wake_token(key, 17, 4, token);
    assert(rs_feedback(key, 17, token) == 4);
    assert(!rs_feedback(key, 18, token));
    return 0;
}
