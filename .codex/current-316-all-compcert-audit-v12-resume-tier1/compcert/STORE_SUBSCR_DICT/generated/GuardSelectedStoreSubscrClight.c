struct _object;
typedef struct _object PyObject;
struct _dictobject;
typedef struct _dictobject PyDictObject;

extern int _PyDict_SetItem_Take2(PyDictObject *dict, PyObject *key, PyObject *value);

int _CRISFast(PyObject *dict, PyObject *key, PyObject *value) {
    int err = _PyDict_SetItem_Take2((PyDictObject *)dict, key, value);
    return err ? -1 : 0;
}

int _CRISGeneric(PyObject *dict, PyObject *key, PyObject *value) {
    int err = _PyDict_SetItem_Take2((PyDictObject *)dict, key, value);
    return err ? -1 : 0;
}
