typedef struct {
    void *result;
    int leaf_result;
    int call_error;
} _CRISIsInstanceObservation;

extern int _CRISSelectedIsInstance(void *instance, void *cls);

int _CRISFastNonPythonCallSelected(void *instance, void *cls, void *true_object, void *false_object, _CRISIsInstanceObservation *out)
{
    int retval;
    retval = _CRISSelectedIsInstance(instance, cls);
    out->leaf_result = retval;
    if (retval < 0) {
        out->result = (void *)0;
        out->call_error = 1;
        return -1;
    }
    out->result = retval ? true_object : false_object;
    out->call_error = 0;
    return 0;
}

int _CRISGenericNonPythonCallSelected(void *instance, void *cls, void *true_object, void *false_object, _CRISIsInstanceObservation *out)
{
    if (0) {
        return -2;
    }
    else {
    int retval;
    retval = _CRISSelectedIsInstance(instance, cls);
    out->leaf_result = retval;
    if (retval < 0) {
        out->result = (void *)0;
        out->call_error = 1;
        return -1;
    }
    out->result = retval ? true_object : false_object;
    out->call_error = 0;
    return 0;
    }
}
