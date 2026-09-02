struct _object;
typedef struct _object PyObject;

extern PyObject *list_slice_subscript(PyObject *container, PyObject *key);

PyObject *_CRISFast(PyObject *container, PyObject *key) {
    return list_slice_subscript(container, key);
}

PyObject *_CRISGeneric(PyObject *container, PyObject *key) {
    return list_slice_subscript(container, key);
}
