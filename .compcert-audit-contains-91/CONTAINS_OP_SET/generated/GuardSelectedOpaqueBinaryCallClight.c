struct _object;
typedef struct _object PyObject;
struct _setobject;
typedef struct _setobject PySetObject;

extern int _PySet_Contains(PySetObject *container, PyObject *key);

int _CRISFast(PyObject *container, PyObject *key, int oparg) {
    int res = _PySet_Contains((PySetObject *)container, key);
    if (res < 0) {
        return -1;
    }
    return (res ^ oparg) ? 1 : 0;
}

int _CRISGeneric(PyObject *container, PyObject *key, int oparg) {
    int res = _PySet_Contains((PySetObject *)container, key);
    if (res < 0) {
        return -1;
    }
    return (res ^ oparg) ? 1 : 0;
}
