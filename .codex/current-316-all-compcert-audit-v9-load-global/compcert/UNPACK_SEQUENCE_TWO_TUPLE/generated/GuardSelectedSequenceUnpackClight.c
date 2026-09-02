struct _object;
typedef struct _object PyObject;

extern void _CRISObservedNewReference(PyObject *object);
extern void _CRISObservedCloseInput(PyObject *object);

int _CRISFast(PyObject **items, PyObject **out,
              unsigned long count, PyObject *input) {
    unsigned long i = count;
    while (i > 0) {
        PyObject *item;
        i--;
        item = items[i];
        _CRISObservedNewReference(item);
        *out = item;
        out++;
    }
    _CRISObservedCloseInput(input);
    return 1;
}

int _CRISGeneric(PyObject **items, PyObject **out,
                 unsigned long count, PyObject *input) {
    unsigned long i = count;
    while (i > 0) {
        PyObject *item;
        i--;
        item = items[i];
        _CRISObservedNewReference(item);
        *out = item;
        out++;
    }
    _CRISObservedCloseInput(input);
    return 1;
}
