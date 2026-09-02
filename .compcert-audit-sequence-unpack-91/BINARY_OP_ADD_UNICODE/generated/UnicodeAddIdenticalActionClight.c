typedef struct PyObject PyObject;

extern PyObject *PyUnicode_Concat(PyObject *left, PyObject *right);

PyObject *_CRISFast(PyObject *left, PyObject *right)
{
    return PyUnicode_Concat(left, right);
}

PyObject *_CRISGeneric(PyObject *left, PyObject *right)
{
    return PyUnicode_Concat(left, right);
}
