struct _object;
typedef struct _object PyObject;


int _CRISFast(PyObject **selected_cell, PyObject *value) {
    *selected_cell = value;
    return 0;
}

int _CRISGeneric(PyObject **selected_cell, PyObject *value) {
    *selected_cell = value;
    return 0;
}
