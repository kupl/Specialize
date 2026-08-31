struct _object;
typedef struct _object PyObject;

extern int dict_contains(PyObject *container, PyObject *key);

int _CRISFast(PyObject *container, PyObject *key, int oparg) {
    int res = dict_contains(container, key);
    if (res < 0) {
        return -1;
    }
    return (res ^ oparg) ? 1 : 0;
}

int _CRISGeneric(PyObject *container, PyObject *key, int oparg) {
    int res = dict_contains(container, key);
    if (res < 0) {
        return -1;
    }
    return (res ^ oparg) ? 1 : 0;
}
