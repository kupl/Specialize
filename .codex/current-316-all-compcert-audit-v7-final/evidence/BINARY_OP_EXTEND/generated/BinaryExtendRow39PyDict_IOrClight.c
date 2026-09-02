typedef struct _object PyObject;

extern PyObject *_PyDict_IOr(PyObject *left, PyObject *right);

PyObject *_CRISFast(PyObject *left, PyObject *right)
{
    return _PyDict_IOr(left, right);
}

PyObject *_CRISGeneric(PyObject *left, PyObject *right)
{
    return _PyDict_IOr(left, right);
}
