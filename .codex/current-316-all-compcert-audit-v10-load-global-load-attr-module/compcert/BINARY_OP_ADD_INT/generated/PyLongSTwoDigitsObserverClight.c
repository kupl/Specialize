#include <stdint.h>
#define assert(condition) ((void)0)

typedef uint32_t digit;
typedef int64_t stwodigits;

typedef struct _PyLongValue {
    uintptr_t lv_tag;
    digit ob_digit[1];
} _PyLongValue;

typedef struct _object {
    int64_t ob_refcnt_full;
    void *ob_type;
} PyObject;

typedef struct _longobject {
    PyObject ob_base;
    _PyLongValue long_value;
} PyLongObject;

stwodigits
_CRIS_release_compact_value(const PyLongObject *op)
{
    stwodigits sign;
    sign = 1 - (op->long_value.lv_tag & UINT64_C(3));
    return sign * (stwodigits)op->long_value.ob_digit[0];
}

stwodigits
_CRIS_observe_stwodigits(const PyLongObject *op)
{
    uint64_t tag = op->long_value.lv_tag;
    int64_t sign = 1 - (tag & UINT64_C(3));
    uint64_t magnitude = (uint64_t)op->long_value.ob_digit[0];
    if ((tag >> 3) > 1) {
        magnitude +=
            ((uint64_t)op->long_value.ob_digit[1]) << UINT64_C(30);
    }
    return sign * (int64_t)magnitude;
}

#define medium_value(op) _CRIS_release_compact_value(op)

