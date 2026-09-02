#include <stdint.h>

typedef intptr_t Py_ssize_t;
typedef struct _typeobject PyTypeObject;
typedef struct _object {
    Py_ssize_t ob_refcnt;
    PyTypeObject *ob_type;
} PyObject;
typedef struct {
    PyObject ob_base;
    double ob_fval;
} PyFloatObject;

extern PyObject *PyFloat_FromDouble(double value);

PyObject *_CRISFast(PyObject *left, PyObject *right)
{
    double result = ((PyFloatObject *)left)->ob_fval + ((PyFloatObject *)right)->ob_fval;
    return PyFloat_FromDouble(result);
}

PyObject *_CRISGeneric(PyObject *left, PyObject *right)
{
    double result = ((PyFloatObject *)left)->ob_fval + ((PyFloatObject *)right)->ob_fval;
    return PyFloat_FromDouble(result);
}
