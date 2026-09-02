typedef struct {
    void *result;
    int leaf_result;
    int call_error;
} _CRISListAppendObservation;

extern int _CRISSelectedListAppend(void *self, void *arg);

int _CRISFastNonPythonCallSelected(void *self, void *arg, void *none_object, _CRISListAppendObservation *out)
{
    int err;
    err = _CRISSelectedListAppend(self, arg);
    out->leaf_result = err;
    if (err != 0) {
        out->result = (void *)0;
        out->call_error = 1;
        return -1;
    }
    out->result = none_object;
    out->call_error = 0;
    return 0;
}

int _CRISGenericNonPythonCallSelected(void *self, void *arg, void *none_object, _CRISListAppendObservation *out)
{
    if (0) {
        return -2;
    }
    else {
    int err;
    err = _CRISSelectedListAppend(self, arg);
    out->leaf_result = err;
    if (err != 0) {
        out->result = (void *)0;
        out->call_error = 1;
        return -1;
    }
    out->result = none_object;
    out->call_error = 0;
    return 0;
    }
}
