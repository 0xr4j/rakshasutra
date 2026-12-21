/* Board-independent bench model. Sample a debounced button and acceleration in mg. */
#ifndef RS_BAND_H
#define RS_BAND_H
#include "../rakshasutra_pole/rs_core.h"

typedef struct {
    uint32_t down_at, released_at, impact_at, alarm_at;
    uint8_t pressed, held, second, armed, fall, kind, alarming;
} rs_band;

/* Start zeroed. Poll at least every 100 ms with an unsigned millisecond clock. */
void rs_sample(rs_band *b, uint32_t now, int down, unsigned mg);
unsigned rs_advertise(const rs_band *b, const uint8_t key[16], uint16_t slot, uint8_t role,
                      uint8_t battery, uint8_t frame[RS_FRAME_LEN]);
/* Return the verified feedback pattern, zero for an invalid command. */
uint8_t rs_feedback(const uint8_t key[16], uint16_t slot, const uint8_t token[8]);
#endif
