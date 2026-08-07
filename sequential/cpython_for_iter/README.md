# CPython FOR_ITER specialization

This directory proves all five CPython 3.15.0b4 `FOR_ITER_*`
specializations end to end. The source join covers:

- the ordered `_Py_Specialize_ForIter` installation paths;
- the expanded bytecode macros, guards, deopts, jumps, and error exits;
- `_PyForIter_VirtualIteratorNext`'s tagged-index versus `tp_iternext`
  generic dispatch;
- `_PyEval_GetIter` as the producer of the tagged-zero marker used by the
  virtual protocol.

`ForIter.v` distinguishes a yielded item, normal exhaustion, an exception,
and deoptimization. It models list/tuple indexed iteration, range mutation,
generator resumption at the bytecode-observable boundary, and virtual
error-versus-exhaustion behavior.

Two counterexamples show why execution guards alone are insufficient. Exact
range type does not imply the NULL marker protocol, and the virtual rule's
non-NULL guard does not itself imply that `_tp_iteritem` is callable. Those
facts are carried by the generated source construction certificate.

The remaining hybrid contracts connect current runtime type slots to the
GET_ITER-selected protocol, direct list/tuple/range operations to their
generic helpers, and generator frame-push execution to `tp_iternext` through
resumption. Allocation failure and free-threaded behavior remain excluded.

All five rules share the name-independent
`iterator.for-iter-tagged-dispatch.v1` template. Installer branch order,
tagged/NULL marker provenance, typed guards, action effects, exhaustion jumps,
and exception behavior select the variant; opcode and uop spellings do not.

Run the drift and proof gate with:

```sh
make check-cpython-for-iter CPYTHON_ROOT=/path/to/cpython
```
