struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *value);



PyObject *_CRISFast(PyObject **selected_descriptor, PyObject *owner) {
    PyObject *result = *selected_descriptor;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);

    return result;
}

PyObject *_CRISGeneric(PyObject **selected_descriptor, PyObject *owner) {
    PyObject *result = *selected_descriptor;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);

    return result;
}
