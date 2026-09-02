typedef struct {
    void *result;
    void **arguments;
    int total_args;
    void *kwnames;
    int call_error;
} _CRISKeywordCallObservation;

extern void *_CRISSelectedKeywordVectorcall(
    void *callable, void **arguments, int total_args, void *kwnames);

int _CRISFastNonPythonCallSelected(void *callable, void **args, int oparg, int has_self, void *kwnames, _CRISKeywordCallObservation *out)
{
    void **arguments;
    int total_args;
    void *res;
    total_args = oparg;
    arguments = args;
    if (has_self) {
        arguments--;
        total_args++;
    }
    out->arguments = arguments;
    out->total_args = total_args;
    out->kwnames = kwnames;
    res = _CRISSelectedKeywordVectorcall(
        callable, arguments, total_args, kwnames);
    out->result = res;
    out->call_error = (res == (void *)0);
    if (res == (void *)0) {
        return -1;
    }
    return 0;
}

int _CRISGenericNonPythonCallSelected(void *callable, void **args, int oparg, int has_self, void *kwnames, _CRISKeywordCallObservation *out)
{
    if (0) {
        return -2;
    }
    else {
    void **arguments;
    int total_args;
    void *res;
    total_args = oparg;
    arguments = args;
    if (has_self) {
        arguments--;
        total_args++;
    }
    out->arguments = arguments;
    out->total_args = total_args;
    out->kwnames = kwnames;
    res = _CRISSelectedKeywordVectorcall(
        callable, arguments, total_args, kwnames);
    out->result = res;
    out->call_error = (res == (void *)0);
    if (res == (void *)0) {
        return -1;
    }
    return 0;
    }
}
