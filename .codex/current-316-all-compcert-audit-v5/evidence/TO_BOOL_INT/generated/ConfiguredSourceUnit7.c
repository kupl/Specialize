void _Py_SetImmortalUntracked(void *op)
{

    if (_Py_IsImmortal(((PyObject*)((op))))) {
        return;
    }






    op->ob_flags = (1 << 0);
    op->ob_refcnt = (3ULL << 30);



}

void _Py_SetImmortal(void *op)
{
    if (PyObject_IS_GC(op) && _PyObject_GC_IS_TRACKED(((PyObject*)(op)))) {
        _PyObject_GC_UNTRACK(((PyObject*)((op))));
    }
    _Py_SetImmortalUntracked(op);
}
