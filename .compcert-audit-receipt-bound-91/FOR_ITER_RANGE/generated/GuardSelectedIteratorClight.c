typedef struct {
    long start;
    long step;
    long remaining;
} _CRISRangeState;

typedef struct {
    void *iterable;
    void *next;
    long start;
    long step;
    long remaining;
    unsigned long ip_delta;
    int outcome;
    int error;
} _CRISForIterRangeObservation;

extern void *_CRISRangeBoxLong(long value);
extern void _CRISUnselectedForIter(
    void *iterable, _CRISForIterRangeObservation *out);

void _CRISFastGetIterSelected(
    void *iterable, _CRISRangeState *state, unsigned long oparg,
    _CRISForIterRangeObservation *out)
{
    out->iterable = iterable;
    out->step = state->step;
    if (state->remaining <= 0) {
        out->next = (void *)0;
        out->start = state->start;
        out->remaining = state->remaining;
        out->ip_delta = oparg + 2;
        out->outcome = 0;
        out->error = 0;
    }
    else {
        long value = state->start;
        state->start = value + state->step;
        state->remaining--;
        void *boxed = _CRISRangeBoxLong(value);
        out->next = boxed;
        out->start = state->start;
        out->remaining = state->remaining;
        if (boxed == (void *)0) {
            out->ip_delta = 0;
            out->outcome = 2;
            out->error = 1;
        }
        else {
            out->ip_delta = 1;
            out->outcome = 1;
            out->error = 0;
        }
    }
}

void _CRISGenericGetIterSelected(
    void *iterable, _CRISRangeState *state, unsigned long oparg,
    _CRISForIterRangeObservation *out)
{
    if (1) {
        out->iterable = iterable;
    out->step = state->step;
    if (state->remaining <= 0) {
        out->next = (void *)0;
        out->start = state->start;
        out->remaining = state->remaining;
        out->ip_delta = oparg + 2;
        out->outcome = 0;
        out->error = 0;
    }
    else {
        long value = state->start;
        state->start = value + state->step;
        state->remaining--;
        void *boxed = _CRISRangeBoxLong(value);
        out->next = boxed;
        out->start = state->start;
        out->remaining = state->remaining;
        if (boxed == (void *)0) {
            out->ip_delta = 0;
            out->outcome = 2;
            out->error = 1;
        }
        else {
            out->ip_delta = 1;
            out->outcome = 1;
            out->error = 0;
        }
    }
    }
    else {
        _CRISUnselectedForIter(iterable, out);
    }
}
