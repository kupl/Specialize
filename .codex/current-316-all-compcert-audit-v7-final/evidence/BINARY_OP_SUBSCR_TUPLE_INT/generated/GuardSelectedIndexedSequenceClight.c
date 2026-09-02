struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *object);


PyObject *_CRISFast(PyObject **items, unsigned long index) {
    PyObject *result = items[index];
    _CRISObservedNewReference(result);
    return result;
}

PyObject *_CRISGeneric(PyObject **items, unsigned long index) {
    PyObject *result = items[index];
    _CRISObservedNewReference(result);
    return result;
}
