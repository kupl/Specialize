void _CRISCleanupMacroProbe0(void *self)
{
    _PyFreeList_Free(&_Py_freelists_GET()->ints, ((PyObject*)((self))), 100, PyObject_Free);
}

void _PyFreeList_Free(void *fl, void *obj, void *maxsize, void *dofree)
{
    if (!_PyFreeList_Push(fl, obj, maxsize)) {
        dofree(obj);
    }
}

void _PyFreeList_Push(void *fl, void *obj, void *maxsize)
{
    if (fl->size < maxsize && fl->size >= 0) {
        *(void **)obj = fl->freelist;
        fl->freelist = obj;
        fl->size++;
        ((void)0);
        return 1;
    }
    return 0;
}

void _Py_freelists_GET(void)
{
# 28 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_freelist.h"
    PyInterpreterState *interp = _PyInterpreterState_GET();
    return &interp->object_state.freelists;

}
