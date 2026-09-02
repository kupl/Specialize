typedef struct {
    void *iterable;
    int marker_kind;
    int error;
} _CRISGetIterObservation;

extern void _CRISUnselectedVirtualIterator(
    void *iterable, _CRISGetIterObservation *out);
extern void _CRISUnselectedTraditionalIterator(
    void *iterable, _CRISGetIterObservation *out);
extern void _CRISUnselectedAfterVirtualIterator(
    void *iterable, _CRISGetIterObservation *out);

void _CRISFastGetIterSelected(
    void *iterable, _CRISGetIterObservation *out)
{
    out->iterable = iterable;
            out->marker_kind = 0;
            out->error = 0;
}

void _CRISGenericGetIterSelected(
    void *iterable, _CRISGetIterObservation *out)
{
    if (0) {
        _CRISUnselectedVirtualIterator(iterable, out);
    }
    else {
        if (1) {
            out->iterable = iterable;
            out->marker_kind = 0;
            out->error = 0;
        }
        else {
            _CRISUnselectedTraditionalIterator(iterable, out);
        }
    }
}
