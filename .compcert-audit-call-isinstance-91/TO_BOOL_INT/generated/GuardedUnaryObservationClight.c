extern _Bool _PyLong_IsZero(const void *value);

extern void _CRISStackRefClose(const void *value);

extern void _CRISStackCommitBool(int result);

int _CRISFast(const void * value)
{
    int result = !_PyLong_IsZero(value);
    _CRISStackRefClose(value);
    _CRISStackCommitBool(result);
    return result;
}

int _CRISGeneric(const void * value)
{
    int result = !_PyLong_IsZero(value);
    _CRISStackRefClose(value);
    _CRISStackCommitBool(result);
    return result;
}
