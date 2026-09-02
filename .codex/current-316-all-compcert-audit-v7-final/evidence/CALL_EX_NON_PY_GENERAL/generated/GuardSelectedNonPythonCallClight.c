typedef struct {
    void *result;
    void *arguments;
    int total_args;
    int call_error;
    int periodic_error;
} _CRISNonPythonCallObservation;

extern void *_CRISNormalizeCallArgs(void *func, void *callargs);
extern void *_CRISSelectedPyObjectCall(
    void *func, void *callargs, void *kwargs);
extern void _CRISCloseStackRef(void *value);
extern int check_periodics_at_end(void *tstate, void *frame);

int _CRISFastNonPythonCallSelected(void *func, void *callargs, void *kwargs, void *tstate, void *frame, _CRISNonPythonCallObservation *out)
{
    void *normalized;
    void *result;
    int err;
    normalized = _CRISNormalizeCallArgs(func, callargs);
    out->arguments = normalized;
    out->total_args = 0;
    out->periodic_error = 0;
    if (normalized == (void *)0) {
        out->result = (void *)0;
        out->call_error = 1;
        return -3;
    }
    result = _CRISSelectedPyObjectCall(func, normalized, kwargs);
    _CRISCloseStackRef(kwargs);
    _CRISCloseStackRef(normalized);
    _CRISCloseStackRef(func);
    out->result = result;
    out->call_error = (result == (void *)0);
    if (result == (void *)0) {
        return -1;
    }
    err = check_periodics_at_end(tstate, frame);
    out->periodic_error = err;
    if (err != 0) {
        return err;
    }
    return 0;
}

int _CRISGenericNonPythonCallSelected(void *func, void *callargs, void *kwargs, void *tstate, void *frame, _CRISNonPythonCallObservation *out)
{
    if (0) {
        return -2;
    }
    else {
    void *normalized;
    void *result;
    int err;
    normalized = _CRISNormalizeCallArgs(func, callargs);
    out->arguments = normalized;
    out->total_args = 0;
    out->periodic_error = 0;
    if (normalized == (void *)0) {
        out->result = (void *)0;
        out->call_error = 1;
        return -3;
    }
    result = _CRISSelectedPyObjectCall(func, normalized, kwargs);
    _CRISCloseStackRef(kwargs);
    _CRISCloseStackRef(normalized);
    _CRISCloseStackRef(func);
    out->result = result;
    out->call_error = (result == (void *)0);
    if (result == (void *)0) {
        return -1;
    }
    err = check_periodics_at_end(tstate, frame);
    out->periodic_error = err;
    if (err != 0) {
        return err;
    }
    return 0;
    }
}
