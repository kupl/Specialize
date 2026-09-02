#include <assert.h>
#include <stdint.h>

typedef struct _PyObject PyObject;
typedef struct {
    uintptr_t bits;
} _PyStackRef;

#define Py_TAG_REFCNT 1
#define BITS_TO_PTR(REF) ((PyObject *)((REF).bits))

extern void Py_DECREF_MORTAL(PyObject *object);
static inline int
PyStackRef_RefcountOnObject(_PyStackRef ref)
{
    return (ref.bits & Py_TAG_REFCNT) == 0;
}

static inline void
PyStackRef_CLOSE(_PyStackRef ref)
{
    assert(!PyStackRef_IsNull(ref));
    if (PyStackRef_RefcountOnObject(ref)) {
        Py_DECREF_MORTAL(BITS_TO_PTR(ref));
    }
}

static inline void
PyStackRef_XCLOSE(_PyStackRef ref)
{
    assert(ref.bits != 0);
    if (PyStackRef_RefcountOnObject(ref)) {
        assert(!PyStackRef_IsNull(ref));
        Py_DECREF_MORTAL(BITS_TO_PTR(ref));
    }
}

void _CRISCloseProbe(_PyStackRef ref)
{
    PyStackRef_CLOSE(ref);
}

void _CRISFastCleanupProbe(_PyStackRef ref)
{
    PyStackRef_XCLOSE(ref);
}


void _CRISFastSourceCleanup(_PyStackRef value)
{
    PyStackRef_XCLOSE(value);
}

void _CRISGenericSourceCleanup(_PyStackRef value)
{
    PyStackRef_CLOSE(value);
}

void _CRISStackRefClose(_PyStackRef value)
{
    PyStackRef_CLOSE(value);
}


extern void _CRISStackCommitBool(int result);

int _CRISFast(_PyStackRef cleanup_value)
{
    int result = 1;
    _CRISStackRefClose(cleanup_value);
    _CRISStackCommitBool(result);
    return result;
}

int _CRISGeneric(_PyStackRef cleanup_value)
{
    int result = 1;
    _CRISStackRefClose(cleanup_value);
    _CRISStackCommitBool(result);
    return result;
}
