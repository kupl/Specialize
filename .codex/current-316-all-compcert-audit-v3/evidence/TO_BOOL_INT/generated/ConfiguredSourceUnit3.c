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

void _PyFreeList_Free(void *fl, void *obj, void *maxsize, void *dofree)
{
    if (!_PyFreeList_Push(fl, obj, maxsize)) {
        dofree(obj);
    }
}
