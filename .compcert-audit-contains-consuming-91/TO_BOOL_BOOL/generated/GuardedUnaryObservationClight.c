extern void _CRISStackCommitBool(int result);

int _CRISFast(int value)
{
    int result = value ? 1 : 0;
    _CRISStackCommitBool(result);
    return result;
}

int _CRISGeneric(int value)
{
    int result = value ? 1 : 0;
    _CRISStackCommitBool(result);
    return result;
}
