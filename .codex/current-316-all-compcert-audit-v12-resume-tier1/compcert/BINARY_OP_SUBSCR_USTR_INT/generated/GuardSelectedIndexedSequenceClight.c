struct _object;
typedef struct _object PyObject;

extern void _CRISObservedImmortalBorrow(PyObject *object);


PyObject *_CRISFast(PyObject **ascii_singletons, unsigned long codepoint) {
    PyObject *result = ascii_singletons[codepoint];
    _CRISObservedImmortalBorrow(result);
    return result;
}

PyObject *_CRISGeneric(PyObject **ascii_singletons, unsigned long codepoint) {
    PyObject *result = ascii_singletons[codepoint];
    _CRISObservedImmortalBorrow(result);
    return result;
}
