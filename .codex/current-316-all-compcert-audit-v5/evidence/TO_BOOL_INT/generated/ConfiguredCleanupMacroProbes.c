#define Py_BUILD_CORE 1
#include "Python.h"
#include "internal/pycore_freelist.h"

void _CRISCleanupMacroProbe0(void *self)
{
    _Py_FREELIST_FREE(ints, self, PyObject_Free);
}
