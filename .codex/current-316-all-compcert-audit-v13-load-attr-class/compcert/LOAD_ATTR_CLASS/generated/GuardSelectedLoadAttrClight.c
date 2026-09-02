struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *value);


PyObject *_CRISFast(PyObject **selected_cell) {
    PyObject *result = *selected_cell;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    return result;
}

PyObject *_CRISGeneric(PyObject **selected_cell) {
    PyObject *result = *selected_cell;
    if (result == 0) {
        return 0;
    }
    _CRISObservedNewReference(result);
    return result;
}
