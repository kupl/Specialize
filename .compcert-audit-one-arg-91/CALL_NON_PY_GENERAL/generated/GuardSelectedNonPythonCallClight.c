typedef struct {
    void *result;
    void **arguments;
    int total_args;
    int call_error;
    int periodic_error;
} _CRISNonPythonCallObservation;

extern void *_CRISSelectedVectorcall(
    void *callable, void **arguments, int total_args);
extern int check_periodics_at_end(void *tstate, void *frame);

int _CRISFastNonPythonCallSelected(void *callable, void **args, int oparg, int has_self, void *tstate, void *frame, _CRISNonPythonCallObservation *out)
{
    void **arguments;
    int total_args;
    void *res;
    int err;
    total_args = oparg;
    arguments = args;
    if (has_self) {
        arguments--;
        total_args++;
    }
    res = _CRISSelectedVectorcall(callable, arguments, total_args);
    out->result = res;
    out->arguments = arguments;
    out->total_args = total_args;
    out->call_error = (res == (void *)0);
    out->periodic_error = 0;
    if (res == (void *)0) {
        return -1;
    }
    err = check_periodics_at_end(tstate, frame);
    out->periodic_error = err;
    if (err != 0) {
        return err;
    }
    return 0;
}

int _CRISGenericNonPythonCallSelected(void *callable, void **args, int oparg, int has_self, void *tstate, void *frame, _CRISNonPythonCallObservation *out)
{
    if (0) {
        return -2;
    }
    else {
    void **arguments;
    int total_args;
    void *res;
    int err;
    total_args = oparg;
    arguments = args;
    if (has_self) {
        arguments--;
        total_args++;
    }
    res = _CRISSelectedVectorcall(callable, arguments, total_args);
    out->result = res;
    out->arguments = arguments;
    out->total_args = total_args;
    out->call_error = (res == (void *)0);
    out->periodic_error = 0;
    if (res == (void *)0) {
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
