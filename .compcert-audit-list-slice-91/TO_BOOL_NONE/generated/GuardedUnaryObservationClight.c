extern void _CRISStackCommitBool(int result);

int _CRISFast(void)
{
    int result = 0;
    _CRISStackCommitBool(result);
    return result;
}

int _CRISGeneric(void)
{
    int result = 0;
    _CRISStackCommitBool(result);
    return result;
}
