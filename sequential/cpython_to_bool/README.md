# CPython `TO_BOOL` specializations

This shared proof template covers `TO_BOOL_BOOL`, `TO_BOOL_INT`,
`TO_BOOL_LIST`, `TO_BOOL_NONE`, and `TO_BOOL_STR`. The extractor validates
each guard, expanded macro, direct uop body, deoptimization target, and the
target-specific assignment branch in `_Py_Specialize_ToBool`.

The generic model retains a custom truthiness case that may execute user code
or raise. Exact-value guards exclude that behavior, while guard failure runs
the generic operation after deoptimization.

`TO_BOOL_ALWAYS_TRUE` is covered separately by the hybrid version-guard
schema in the same CRIS theorem. The automatic prover selects its template
from normalized source structure rather than the opcode/uop names. Its
construction extractor joins:

- `check_type_always_true`, which rejects `nb_bool`, `mp_length`, and
  `sq_length`;
- `_PyType_Validate`, which validates under the type lock and assigns a
  nonzero type version;
- `_Py_Specialize_ToBool`, which writes that version and installs the opcode;
- `_GUARD_TYPE_VERSION`, which compares the runtime tag with the cached tag;
- recursive `tp_version_tag` invalidation evidence from `typeobject.c`.

The generated `InstalledInput` carries only the remaining semantic
invalidation contract. This premise is intentionally explicit: the Rocq
model also proves a counterexample showing that a matching numeric version
guard is unsound if truthiness slots can change without invalidation.

The generated proof plan records two trusted boundaries separately: the
source macro's `True` replacement/cleanup step and the residual semantic
stability of the truth-slot property under a matching valid version tag.
