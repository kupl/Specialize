struct _object;
typedef struct _object PyObject;

int _CRISFast(PyObject **items, long index, PyObject *value) {
    items[index] = value;
    return 0;
}

int _CRISGeneric(PyObject **items, long index, PyObject *value) {
    items[index] = value;
    return 0;
}
