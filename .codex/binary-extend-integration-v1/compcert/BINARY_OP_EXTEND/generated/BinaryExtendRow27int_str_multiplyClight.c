typedef struct _object PyObject;

extern PyObject *_PyUnicode_Repeat(PyObject *sequence, long count);

PyObject *_CRISFast(PyObject *lhs, PyObject *rhs, long count, int count_error)
{
    if (count == -1 && count_error) {
        return (PyObject *)0;
    }
    return _PyUnicode_Repeat(rhs, count);
}

PyObject *_CRISGeneric(PyObject *lhs, PyObject *rhs, long count, int count_error)
{
    if (count == -1 && count_error) {
        return (PyObject *)0;
    }
    return _PyUnicode_Repeat(rhs, count);
}
