extern void _CRISEmscriptenSignalsPeriodically(void);
extern void _CRISQSBRQuiescentState(void *tstate);
extern int _CRISPeriodicEventsPending(void *tstate);
extern int _Py_HandlePending(void *tstate);

int _CRISFast(void *tstate)
{
    _CRISEmscriptenSignalsPeriodically();
    _CRISQSBRQuiescentState(tstate);
    if (_CRISPeriodicEventsPending(tstate)) {
        int err = _Py_HandlePending(tstate);
        if (err != 0) {
            return err;
        }
    }
    return 0;
}

int _CRISGeneric(void *tstate)
{
    _CRISEmscriptenSignalsPeriodically();
    _CRISQSBRQuiescentState(tstate);
    if (_CRISPeriodicEventsPending(tstate)) {
        int err = _Py_HandlePending(tstate);
        if (err != 0) {
            return err;
        }
    }
    return 0;
}
