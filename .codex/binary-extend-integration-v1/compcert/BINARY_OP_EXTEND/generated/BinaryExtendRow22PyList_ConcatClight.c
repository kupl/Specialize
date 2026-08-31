typedef struct _object PyObject;

extern PyObject *_PyList_Concat(PyObject *left, PyObject *right);

PyObject *_CRISFast(PyObject *left, PyObject *right)
{
    return _PyList_Concat(left, right);
}

PyObject *_CRISGeneric(PyObject *left, PyObject *right)
{
    return _PyList_Concat(left, right);
}
