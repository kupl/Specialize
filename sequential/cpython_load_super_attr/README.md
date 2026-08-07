# CPython `LOAD_SUPER_ATTR` refinement

This example connects CPython 3.15's compiler lowering, specialization
installer, generic bytecode, specialized uops, and `super` lookup helpers to
Rocq and CRIS proofs for `LOAD_SUPER_ATTR_ATTR` and
`LOAD_SUPER_ATTR_METHOD`.

The proof has two important contextual boundaries:

- `super(...).__class__` is deliberately excluded by
  `can_optimize_super_call`. The model contains an executable counterexample
  showing that the runtime exact-`super`/type guards alone would be unsound:
  `super_getattro` special-cases `__class__`, while `_PySuper_Lookup` does not.
- The METHOD generic path yields a bound callable plus `NULL`; the specialized
  method-descriptor path may yield an unbound callable plus `self`. Raw stacks
  differ. Refinement is therefore stated after the compiler-certified
  following `CALL` or `CALL_KW`, where both shapes perform the same call.

The source construction certificate checks the low-bit opcode encoding,
installer target selection, generic vectorcall/getattr route, exact-super and
type guards, descriptor routing, exception exits, and method call shape.
The automatic prover binds this certificate through the structural template
`load-super-attr.compiler-certified-context.v1`; it does not dispatch on the
opcode name. ATTR and METHOD receive distinct normalized variants and artifact
slots, and any drift in their compiler, guard, action, stack/effect, or
observation protocols fails closed before the Rocq kernel is invoked.
`supercheck`, MRO/descriptor details, allocation failure, reference counting,
free-threaded interference, tracing/profiling, Tier 2/JIT, signals, and C stack
exhaustion remain explicit trusted or excluded contracts.

Run the pinned-source drift gate and the CRIS proof with:

```sh
opam exec --switch=. -- make check-cpython-load-super-attr
```

The generated construction certificate is
`generated/LoadSuperAttrConstructionExtracted.v`; the two execution
certificates are `generated/LoadSuperAttrAttrExtracted.v` and
`generated/LoadSuperAttrMethodExtracted.v`. None of these generated modules
introduces an `Axiom` or `Parameter`; the residual contracts are fields of the
source-certified input and are discharged by the logical model.
