struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *value);

extern void _CRISObservedRetainedSelf(PyObject *owner);


PyObject *_CRISFast(PyObject **selected_descriptor, PyObject *owner) {
    PyObject *result = *selected_descriptor;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    _CRISObservedRetainedSelf(owner);

    return result;
}

PyObject *_CRISGeneric(PyObject **selected_descriptor, PyObject *owner) {
    PyObject *result = *selected_descriptor;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    _CRISObservedRetainedSelf(owner);

    return result;
}
