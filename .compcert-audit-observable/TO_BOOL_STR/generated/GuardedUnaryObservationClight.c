#include <stdint.h>

typedef intptr_t _CRISPySsize;

extern void _CRISStackRefClose(const void *value);

extern void _CRISStackCommitBool(int result);

int _CRISFast(const void *value, const void *empty_singleton, const _CRISPySsize *length_cell)
{
    int fast_truth = value != empty_singleton;
    _CRISPySsize length = *length_cell;
    int generic_truth = length > 0;
    int generic_error = length < 0;
    int result = fast_truth + 2 * generic_truth + 4 * generic_error;
    _CRISStackRefClose(value);
    _CRISStackCommitBool(fast_truth);
    return result;
}

int _CRISGeneric(const void *value, const void *empty_singleton, const _CRISPySsize *length_cell)
{
    int fast_truth = value != empty_singleton;
    _CRISPySsize length = *length_cell;
    int generic_truth = length > 0;
    int generic_error = length < 0;
    int result = fast_truth + 2 * generic_truth + 4 * generic_error;
    _CRISStackRefClose(value);
    _CRISStackCommitBool(fast_truth);
    return result;
}
