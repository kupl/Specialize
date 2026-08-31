void PyObject_Free(void *ptr)
{
    ((void)0);
    (_PyRuntime.allocators.standard.obj).free((_PyRuntime.allocators.standard.obj).ctx, ptr);
}
