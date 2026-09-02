typedef struct {
    void *iterable;
    void *next;
    unsigned long next_index;
    unsigned long ip_delta;
    int outcome;
    int error;
} _CRISForIterVirtualObservation;

extern void *_CRISVirtualIterItem(
    void *iterable, long index, long *next_index);
extern void _CRISUnselectedForIter(
    void *iterable, _CRISForIterVirtualObservation *out);

void _CRISFastGetIterSelected(
    void *iterable, unsigned long index, unsigned long oparg,
    _CRISForIterVirtualObservation *out)
{
    long selected_index;
    void *selected_next;
    selected_index = (long)index;
    selected_next = _CRISVirtualIterItem(
        iterable, (long)index, &selected_index);
    out->iterable = iterable;
    if (selected_next == (void *)0) {
        out->next = (void *)0;
        out->next_index = 0;
        out->ip_delta = oparg + 2;
        if (selected_index < 0) {
            out->outcome = 2;
            out->error = 1;
        }
        else {
            out->outcome = 0;
            out->error = 0;
        }
    }
    else {
        out->next = selected_next;
        out->next_index = (unsigned long)selected_index;
        out->ip_delta = 1;
        out->outcome = 1;
        out->error = 0;
    }
}

void _CRISGenericGetIterSelected(
    void *iterable, unsigned long index, unsigned long oparg,
    _CRISForIterVirtualObservation *out)
{
    long selected_index;
    void *selected_next;
    if (1) {
        selected_index = (long)index;
    selected_next = _CRISVirtualIterItem(
        iterable, (long)index, &selected_index);
    out->iterable = iterable;
    if (selected_next == (void *)0) {
        out->next = (void *)0;
        out->next_index = 0;
        out->ip_delta = oparg + 2;
        if (selected_index < 0) {
            out->outcome = 2;
            out->error = 1;
        }
        else {
            out->outcome = 0;
            out->error = 0;
        }
    }
    else {
        out->next = selected_next;
        out->next_index = (unsigned long)selected_index;
        out->ip_delta = 1;
        out->outcome = 1;
        out->error = 0;
    }
    }
    else {
        _CRISUnselectedForIter(iterable, out);
    }
}
