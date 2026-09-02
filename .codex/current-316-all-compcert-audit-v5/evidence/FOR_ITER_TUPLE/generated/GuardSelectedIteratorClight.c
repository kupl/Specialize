typedef struct {
    void *iterable;
    void *next;
    unsigned long next_index;
    unsigned long ip_delta;
    int outcome;
    int error;
} _CRISForIterTupleObservation;

extern void _CRISObservedIncRef(void *item);
extern void _CRISUnselectedForIter(
    void *iterable, _CRISForIterTupleObservation *out);

void _CRISFastGetIterSelected(
    void *iterable, void **items, unsigned long length,
    unsigned long index, unsigned long oparg,
    _CRISForIterTupleObservation *out)
{
    out->iterable = iterable;
    out->error = 0;
    if (index >= length) {
        out->next = (void *)0;
        out->next_index = 0;
        out->ip_delta = oparg + 2;
        out->outcome = 0;
    }
    else {
        out->next = items[index];
        _CRISObservedIncRef(out->next);
        out->next_index = index + 1;
        out->ip_delta = 1;
        out->outcome = 1;
    }
}

void _CRISGenericGetIterSelected(
    void *iterable, void **items, unsigned long length,
    unsigned long index, unsigned long oparg,
    _CRISForIterTupleObservation *out)
{
    if (1) {
        out->iterable = iterable;
    out->error = 0;
    if (index >= length) {
        out->next = (void *)0;
        out->next_index = 0;
        out->ip_delta = oparg + 2;
        out->outcome = 0;
    }
    else {
        out->next = items[index];
        _CRISObservedIncRef(out->next);
        out->next_index = index + 1;
        out->ip_delta = 1;
        out->outcome = 1;
    }
    }
    else {
        _CRISUnselectedForIter(iterable, out);
    }
}
