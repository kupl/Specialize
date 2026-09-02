struct _object;
typedef struct _object PyObject;


extern void _CRISObservedInsertionOrder(PyObject **selected_cell);

int _CRISFast(
        PyObject **selected_cell, PyObject *value, int old_value_is_null) {
    *selected_cell = value;
    if (old_value_is_null) {
        _CRISObservedInsertionOrder(selected_cell);
    }
    return 0;
}

int _CRISGeneric(
        PyObject **selected_cell, PyObject *value, int old_value_is_null) {
    *selected_cell = value;
    if (old_value_is_null) {
        _CRISObservedInsertionOrder(selected_cell);
    }
    return 0;
}
