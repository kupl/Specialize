void _PyLong_IsSmallInt(void *op)
{
    
# 239 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h" 3 4
   ((void) (0))
# 239 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h"
                           ;
    _Bool is_small_int = (op->long_value.lv_tag & (1 << 2)) != 0;
    if (is_small_int) {
        
# 242 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h" 3 4
       ((void) (0))
# 242 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h"
                                    ;
        
# 243 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h" 3 4
       ((void) (0))
# 243 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h"
                                 ;
        
# 244 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h" 3 4
       ((void) (0))
                                                               
# 245 "/home/wonseokoh/cpython-3.15.0b4/Include/internal/pycore_long.h"
                                                              ;
    }
    return is_small_int;
}

void _PyLong_CheckExactAndCompact(void *op)
{
    return _Py_IS_TYPE_impl(((PyObject*)(((op)))), (&PyLong_Type)) && _PyLong_IsCompact((const PyLongObject *)op);
}
