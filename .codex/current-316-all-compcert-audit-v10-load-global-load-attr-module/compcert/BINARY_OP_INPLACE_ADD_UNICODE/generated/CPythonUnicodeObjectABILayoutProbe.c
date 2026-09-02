#include "Python.h"
#include <stddef.h>
#include <stdint.h>
#include <string.h>

_Static_assert(sizeof(PyObject) == 16u, "sizeof PyObject");
_Static_assert(sizeof(struct _PyUnicodeObject_state) == 4u, "sizeof PyUnicodeState");
_Static_assert(sizeof(PyASCIIObject) == 40u, "sizeof PyASCIIObject");
_Static_assert(sizeof(PyCompactUnicodeObject) == 56u, "sizeof PyCompactUnicodeObject");
_Static_assert(sizeof(((PyUnicodeObject *)0)->data) == 8u, "sizeof PyUnicodeData");
_Static_assert(sizeof(PyUnicodeObject) == 64u, "sizeof PyUnicodeObject");
_Static_assert(offsetof(PyObject, ob_refcnt_full) == 0u, "offsetof PyObject.ob_refcnt_full");
_Static_assert(offsetof(PyObject, ob_type) == 8u, "offsetof PyObject.ob_type");
_Static_assert(offsetof(PyASCIIObject, ob_base) == 0u, "offsetof PyASCIIObject.ob_base");
_Static_assert(offsetof(PyASCIIObject, length) == 16u, "offsetof PyASCIIObject.length");
_Static_assert(offsetof(PyASCIIObject, hash) == 24u, "offsetof PyASCIIObject.hash");
_Static_assert(offsetof(PyASCIIObject, state) == 32u, "offsetof PyASCIIObject.state");
_Static_assert(offsetof(PyCompactUnicodeObject, _base) == 0u, "offsetof PyCompactUnicodeObject._base");
_Static_assert(offsetof(PyCompactUnicodeObject, utf8_length) == 40u, "offsetof PyCompactUnicodeObject.utf8_length");
_Static_assert(offsetof(PyCompactUnicodeObject, utf8) == 48u, "offsetof PyCompactUnicodeObject.utf8");
_Static_assert(offsetof(PyUnicodeObject, _base) == 0u, "offsetof PyUnicodeObject._base");
_Static_assert(offsetof(PyUnicodeObject, data) == 56u, "offsetof PyUnicodeObject.data");
_Static_assert(offsetof(PyUnicodeObject, data.any) - offsetof(PyUnicodeObject, data) == 0u, "offsetof PyUnicodeData.any");

int main(void)
{
    uint32_t endian_word = UINT32_C(1);
    PyASCIIObject object;
    uint32_t raw = UINT32_C(0);

    if (((const unsigned char *)&endian_word)[0] != 1u) {
        return 1;
    }
    memset(&object, 0, sizeof(object));
    object.state.interned = 3u;
    memcpy(&raw, &object.state, sizeof(raw));
    if (raw != UINT32_C(3)) {
        return 2;
    }
    memset(&object, 0, sizeof(object));
    object.state.kind = 7u;
    memcpy(&raw, &object.state, sizeof(raw));
    if (raw != UINT32_C(28)) {
        return 3;
    }
    memset(&object, 0, sizeof(object));
    object.state.compact = 1u;
    memcpy(&raw, &object.state, sizeof(raw));
    if (raw != UINT32_C(32)) {
        return 4;
    }
    memset(&object, 0, sizeof(object));
    object.state.ascii = 1u;
    memcpy(&raw, &object.state, sizeof(raw));
    if (raw != UINT32_C(64)) {
        return 5;
    }
    memset(&object, 0, sizeof(object));
    object.state.statically_allocated = 1u;
    memcpy(&raw, &object.state, sizeof(raw));
    if (raw != UINT32_C(128)) {
        return 6;
    }
    return 0;
}
