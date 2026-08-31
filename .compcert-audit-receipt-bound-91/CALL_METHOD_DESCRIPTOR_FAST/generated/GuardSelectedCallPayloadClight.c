#include <stdint.h>

unsigned char PyMethodDescr_Type;
unsigned char PyFunction_Type;

extern void *_CRISObserveNativePayload(
    void *native_entrypoint, void *self, void **arguments,
    intptr_t positional_arity, void *keyword_names);

extern void *_CRISObserveAdmissibleOutcome(
    void *native_result, int error_is_set);

void *_CRISFast(void *native_entrypoint, void *self, void **arguments, intptr_t positional_arity, void *keyword_names)
{
    return _CRISObserveNativePayload(
        native_entrypoint, self, arguments, positional_arity,
        keyword_names);
}

void *_CRISGeneric(void *native_entrypoint, void *self, void **arguments, intptr_t positional_arity, void *keyword_names)
{
    return _CRISObserveNativePayload(
        native_entrypoint, self, arguments, positional_arity,
        keyword_names);
}

void *_CRISFastAdmissibleOutcome(void *native_result, int error_is_set)
{
    return _CRISObserveAdmissibleOutcome(
        native_result, error_is_set);
}

void *_CRISGenericAdmissibleOutcome(void *native_result, int error_is_set)
{
    return _CRISObserveAdmissibleOutcome(
        native_result, error_is_set);
}
