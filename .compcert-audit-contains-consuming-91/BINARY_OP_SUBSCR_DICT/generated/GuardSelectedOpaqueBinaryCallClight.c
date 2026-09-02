struct _object;
typedef struct _object PyObject;

extern PyObject *_PyDict_Subscript(PyObject *container, PyObject *key);

PyObject *_CRISFast(PyObject *container, PyObject *key) {
    return _PyDict_Subscript(container, key);
}

PyObject *_CRISGeneric(PyObject *container, PyObject *key) {
    return _PyDict_Subscript(container, key);
}
