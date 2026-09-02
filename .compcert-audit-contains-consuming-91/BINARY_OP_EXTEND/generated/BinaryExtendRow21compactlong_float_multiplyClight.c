#include <stdint.h>

typedef struct _object PyObject;

extern PyObject *PyFloat_FromDouble(double value);

PyObject *_CRISFast(double float_value, int64_t int_value)
{
    return PyFloat_FromDouble((double)int_value * float_value);
}

PyObject *_CRISGeneric(double float_value, int64_t int_value)
{
    return PyFloat_FromDouble((double)int_value * float_value);
}
