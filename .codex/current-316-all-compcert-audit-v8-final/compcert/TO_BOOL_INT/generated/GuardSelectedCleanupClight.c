#include <assert.h>
#include <stdint.h>

typedef struct _PyObject {
    intptr_t ob_refcnt;
} PyObject;

extern void _CRISReftracerTrack(PyObject *, int);
extern void _CRISUnselectedGuardSelectedDestructor(PyObject *);
extern void _CRISSetImmortal(
    PyObject *);
extern void _CRISFreelistFree(PyObject *);

void _CRISFastGuardSelectedDestructor(
    int route_selector, PyObject *op)
{
    if (route_selector) {
        _CRISSetImmortal(op);
        return;
    }
    _CRISFreelistFree(op);
}

void _CRISGenericGuardSelectedDestructor(
    int route_selector, PyObject *op)
{
    if (1) {
        if (route_selector) {
        _CRISSetImmortal(op);
        return;
    }
    _CRISFreelistFree(op);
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
            if (route_selector) {
        _CRISSetImmortal(op);
        return;
    }
    _CRISFreelistFree(op);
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
                if (route_selector) {
        _CRISSetImmortal(op);
        return;
    }
    _CRISFreelistFree(op);
            }
            else {
                _CRISUnselectedGuardSelectedDestructor(op);
            }
        }
    }
}
