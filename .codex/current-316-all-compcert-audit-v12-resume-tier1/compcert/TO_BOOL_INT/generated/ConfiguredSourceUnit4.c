void _Py_AS_GC(void *op)
{
    char *gc = ((char*)op) - sizeof(PyGC_Head);
    return (PyGC_Head*)gc;
}

void _PyObject_GC_IS_TRACKED(void *op)
{



    PyGC_Head *gc = _Py_AS_GC(op);
    return (gc->_gc_next != 0);

}

void _PyGCHead_NEXT(void *gc)
{
    uintptr_t next = gc->_gc_next;
    return (PyGC_Head*)next;
}

void _PyGCHead_SET_NEXT(void *gc, void *next)
{
    gc->_gc_next = (uintptr_t)next;
}

void _PyGCHead_PREV(void *gc)
{
    uintptr_t prev = (gc->_gc_prev & (((uintptr_t) -1) << 2));
    return (PyGC_Head*)prev;
}

void _PyGCHead_SET_PREV(void *gc, void *prev)
{
    uintptr_t uprev = (uintptr_t)prev;
    
# 162 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_gc.h" 3 4
   ((void) (0))
# 162 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_gc.h"
                                          ;
    gc->_gc_prev = ((gc->_gc_prev & ~(((uintptr_t) -1) << 2)) | uprev);
}

void _PyObject_GC_UNTRACK(void *filename, void *lineno, void *op)
{
    ((void)0)

                                                     ;




    PyGC_Head *gc = _Py_AS_GC(op);
    PyGC_Head *prev = _PyGCHead_PREV(gc);
    PyGC_Head *next = _PyGCHead_NEXT(gc);
    _PyGCHead_SET_NEXT(prev, next);
    _PyGCHead_SET_PREV(next, prev);
    gc->_gc_next = 0;
    gc->_gc_prev &= ((uintptr_t)1);
    struct _gc_runtime_state *gcstate = &_PyInterpreterState_GET()->gc;
    gcstate->heap_size--;

}
