extern void *_CRISCommonUnaryObservation(void *object);

void *_CRISFast(void *object)
{
    return _CRISCommonUnaryObservation(object);
}

void *_CRISGeneric(void *object)
{
    return _CRISCommonUnaryObservation(object);
}

int _CRISFastAdmissibleResidual(int result_error_coherent)
{
    return result_error_coherent;
}

int _CRISGenericAdmissibleResidual(int result_error_coherent)
{
    return result_error_coherent;
}
