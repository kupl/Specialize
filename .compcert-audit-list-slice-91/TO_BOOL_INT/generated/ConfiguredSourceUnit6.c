void _PyObject_IS_GC(void *obj)
{
    PyTypeObject *type = _Py_TYPE_impl(((PyObject*)((obj))));
    return (_PyType_HasFeature((type), (1UL << 14))
            && (type->tp_is_gc == 
# 828 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_object.h" 3 4
                                 ((void *) 0) 
# 828 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_object.h"
                                      || type->tp_is_gc(obj)));
}
