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

typedef uintptr_t _PyStackRef;

_PyStackRef _PyLong_FromSTwoDigits(stwodigits value);

_PyStackRef _CRISGuarded_long_add(PyLongObject *a, PyLongObject *b)
{
stwodigits z = medium_value(a) + medium_value(b);
        return _PyLong_FromSTwoDigits(z);
}

static PyLongObject _CRIS_small_ints[1030];

static PyLongObject *
_CRIS_get_small_int(int64_t value)
{
    return &_CRIS_small_ints[5 + value];
}

extern PyLongObject *_CRIS_freelist_pop_ints(void);
extern PyLongObject *_CRIS_object_malloc(uint64_t size);
extern void _CRIS_object_init_long(PyLongObject *value);
extern PyLongObject *_CRIS_long_alloc_two_digits(void);
extern void _CRIS_no_memory(void);

static int
_CRIS_is_small_int(int64_t value)
{
    return -5 <= value && value < 1025;
}

static int
_CRIS_is_medium_int(int64_t value)
{
    uint64_t value_plus_mask = (uint64_t)value + UINT64_C(1073741823);
    return value_plus_mask < UINT64_C(2147483647);
}

static void
_CRIS_write_medium(PyLongObject *value, int64_t payload)
{
    int sign = payload < 0 ? -1 : 1;
    value->long_value.lv_tag =
        (uint64_t)(1 - sign) | (UINT64_C(1) << 3);
    value->long_value.ob_digit[0] =
        payload < 0 ? (uint32_t)(-payload) : (uint32_t)payload;
}

static void
_CRIS_write_large(PyLongObject *value, int64_t payload)
{
    uint64_t magnitude = payload < 0
        ? (uint64_t)(-payload)
        : (uint64_t)payload;
    value->long_value.lv_tag = payload < 0
        ? UINT64_C(18)
        : UINT64_C(16);
    value->long_value.ob_digit[0] =
        (uint32_t)(magnitude & UINT64_C(1073741823));
    value->long_value.ob_digit[1] =
        (uint32_t)(magnitude >> UINT64_C(30));
}

static PyLongObject *
_CRIS_long_from_medium(int64_t payload)
{
    PyLongObject *value = _CRIS_freelist_pop_ints();
    if (value == (PyLongObject *)0) {
        value = _CRIS_object_malloc(sizeof(PyLongObject));
        if (value == (PyLongObject *)0) {
            _CRIS_no_memory();
            return (PyLongObject *)0;
        }
        _CRIS_object_init_long(value);
    }
    _CRIS_write_medium(value, payload);
    return value;
}

static PyLongObject *
_CRIS_long_from_large(int64_t payload)
{
    PyLongObject *value = _CRIS_long_alloc_two_digits();
    if (value == (PyLongObject *)0) {
        return (PyLongObject *)0;
    }
    _CRIS_write_large(value, payload);
    return value;
}

uintptr_t
_PyLong_FromSTwoDigits(int64_t payload)
{
    if (_CRIS_is_small_int(payload)) {
        return (uintptr_t)_CRIS_get_small_int(payload);
    }
    if (_CRIS_is_medium_int(payload)) {
        return (uintptr_t)_CRIS_long_from_medium(payload);
    }
    return (uintptr_t)_CRIS_long_from_large(payload);
}
