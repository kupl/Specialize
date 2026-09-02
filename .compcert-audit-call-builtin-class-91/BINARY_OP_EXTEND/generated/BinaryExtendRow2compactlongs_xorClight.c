#include <stdint.h>

typedef struct _object PyObject;

extern PyObject *_CRIS_PyLong_FromSignedWord_Observation(int64_t payload);

PyObject *_CRISFast(int64_t left, int64_t right)
{
    return _CRIS_PyLong_FromSignedWord_Observation(left ^ right);
}

PyObject *_CRISGeneric(int64_t left, int64_t right)
{
    return _CRIS_PyLong_FromSignedWord_Observation(left ^ right);
}
