#include <assert.h>
#include <stdint.h>

typedef struct _PyObject {
    intptr_t ob_refcnt;
} PyObject;

extern void _CRISReftracerTrack(PyObject *, int);
extern void _CRISUnselectedGuardSelectedDestructor(PyObject *);
extern void unicode_dealloc(PyObject *);

void _CRISFastGuardSelectedDestructor(
    int route_selector, PyObject *op)
{
    unicode_dealloc(op);
}

void _CRISGenericGuardSelectedDestructor(
    int route_selector, PyObject *op)
{
    if (1) {
        unicode_dealloc(op);
    }
    else {
        _CRISUnselectedGuardSelectedDestructor(op);
    }
}

void _CRISFastGuardSelectedCleanup(
    int refcount_on_object, int route_selector,
    PyObject *op, int destroy_event)
{
    if (refcount_on_object) {
        if (--op->ob_refcnt == 0) {
            _CRISReftracerTrack(op, destroy_event);
            unicode_dealloc(op);
        }
    }
}

void _CRISGenericGuardSelectedCleanup(
    int refcount_on_object, int route_selector,
    PyObject *op, int destroy_event)
{
    if (refcount_on_object) {
        if (--op->ob_refcnt == 0) {
            _CRISReftracerTrack(op, destroy_event);
            if (1) {
                unicode_dealloc(op);
            }
            else {
                _CRISUnselectedGuardSelectedDestructor(op);
            }
        }
    }
}
