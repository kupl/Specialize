# CPython GET_ITER specialization

This directory proves CPython 3.15.0b4's `GET_ITER_SELF` and
`GET_ITER_VIRTUAL` rules end to end. Extraction joins three source regions:

- `_Py_Specialize_GetIter`'s ordered installation branches;
- the expanded execution macros and their runtime type-slot guards in
  `Python/bytecodes.c`;
- `_PyEval_GetIter`'s matching ordered generic branches in `Python/ceval.c`.

The order is proof-relevant. Generic execution gives `_tp_iteritem`
precedence over `tp_iter == PyObject_SelfIter`, while the `GET_ITER_SELF`
runtime guard checks only the latter. The generated construction certificate
therefore carries the negative `_tp_iteritem == NULL` fact derived from the
preceding returning installer branch. `GetIter.v` includes a concrete
counterexample showing that the runtime self guard alone is insufficient.

For these two fast branches the generic helper body is small enough to check
structurally, so no helper-result imaginary specification is needed. The
remaining hybrid boundary connects the type slots observed at installation
to the current runtime object's type slots.

Both rules are selected by the name-independent
`iterator.get-iter-ordered-marker.v1` template. The matcher binds the variant
from installer fallthrough facts, the runtime slot guard, and NULL versus
tagged-zero marker production; opcode and uop spellings are not semantic
selectors.

Run the drift and proof gate with:

```sh
make check-cpython-get-iter CPYTHON_ROOT=/path/to/cpython
```
