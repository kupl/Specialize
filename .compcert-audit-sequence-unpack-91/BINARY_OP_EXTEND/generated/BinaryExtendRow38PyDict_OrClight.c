typedef struct _object PyObject;

extern PyObject *_PyDict_Or(PyObject *left, PyObject *right);

PyObject *_CRISFast(PyObject *left, PyObject *right)
{
    return _PyDict_Or(left, right);
}

PyObject *_CRISGeneric(PyObject *left, PyObject *right)
{
    return _PyDict_Or(left, right);
}
