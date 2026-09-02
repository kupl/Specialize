void _Py_atomic_or_uint8(void *obj, void *value)
{ return __atomic_fetch_or(obj, value, 5); }
