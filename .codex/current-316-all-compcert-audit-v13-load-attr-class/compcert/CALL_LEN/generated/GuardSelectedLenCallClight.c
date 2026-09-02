#include <stdint.h>

extern intptr_t _CRISPyObjectSize(void *object);
extern void *_CRISPyLongFromSsizeT(intptr_t value);

void *_CRISFast(void *object)
{
    intptr_t length = _CRISPyObjectSize(object);
    if (length < 0) {
        return (void *)0;
    }
    return _CRISPyLongFromSsizeT(length);
}

void *_CRISGeneric(void *object)
{
    intptr_t length = _CRISPyObjectSize(object);
    if (length < 0) {
        return (void *)0;
    }
    return _CRISPyLongFromSsizeT(length);
}

int _CRISFastAdmissibleResidual(
    int recursion_entry_succeeded, int result_error_coherent)
{
    return recursion_entry_succeeded && result_error_coherent;
}

int _CRISGenericAdmissibleResidual(
    int recursion_entry_succeeded, int result_error_coherent)
{
    return recursion_entry_succeeded && result_error_coherent;
}
