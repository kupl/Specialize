# CPython versioned `LOAD_ATTR` specializations

This case study demonstrates the hybrid boundary needed for attribute
specializations whose generic path can invoke descriptors or arbitrary Python
code. It targets CPython **v3.15.0b4**
(`0a6fa6274a6c0ab38758302e85e1625920dbd2ad`).

The initial `LOAD_ATTR_INSTANCE_VALUE` extractor records the expanded macro and these conditions from
`Python/bytecodes.c`:

- `_GUARD_TYPE_VERSION`: the owner's type version matches the inline cache;
- `_CHECK_MANAGED_OBJECT_HAS_VALUES`: inline values are valid;
- `_LOAD_ATTR_INSTANCE_VALUE`: the cached slot is non-null;
- the free-threaded retry `DEOPT_IF(true)`, retained in IR but classified
  outside the current proof profile.

The hybrid boundary is now stated at cache construction rather than accepting
the final `cache_sound` property directly. `LoadAttrCacheInvariant.v` models
the writes performed by `specialize_dict_access_inline` and exposes a
`type_version_layout_contract` for the combination of descriptor analysis,
shared inline-key layout, and recursive `tp_version_tag` invalidation. Rocq
derives the execution-time `cache_sound` theorem from that contract.
`CertifiedInput` packages the construction evidence and reusable type-version
contract at the CRIS module boundary. This keeps the final theorem
unconditional while making the trusted hybrid premise visible and auditable.

`LoadAttrCRISProof.v` proves:

```coq
ctx_refines LoadAttrSpecialized.t LoadAttrGeneric.t
```

The generic model records descriptor and user-code events, so the proof is
stronger than result equality that silently ignores those effects.

`LOAD_ATTR_SLOT` is a second end-to-end case in the same CRIS theorem.
The `versioned_property` extractor joins both `OBJECT_SLOT` and
`DUNDER_CLASS` installation branches in `specialize.c` to `_PyAttrCache`'s
physical `(version, index)` layout and then to the cache operands read by
`_GUARD_TYPE_VERSION` and `_LOAD_ATTR_SLOT` in `bytecodes.c`. Its logical
model proves guard sufficiency, guarded refinement, and deopt preservation.
It also contains an executable counterexample showing that a matching numeric
version and a non-null raw slot do not suffice if the descriptor/layout
invalidation contract is omitted.

`LOAD_ATTR_WITH_HINT` is the third end-to-end case. The extractor recovers the
actual enclosing C condition from source forms such as
`if (hint >= dk_nentries) { EXIT_IF(true); }`, instead of misclassifying the
literal macro argument as a free-threaded retry. It joins the
`MATERIALIZED_DICT_HINT` producer to the runtime `(type_version, hint)` reads.
The logical model proves that bounds, Unicode-key identity, and non-null-value
revalidation make the cached lookup agree with ordinary unique-key dictionary
lookup. Descriptor routing remains an explicit type-version hybrid contract;
dictionary key uniqueness is an explicit invariant used by a proved lookup
lemma. Both GIL-disabled ownership and conditional-incref retry paths remain
outside the initial profile.

`LOAD_ATTR_MODULE` is the fourth case in the same theorem. The source
certificate joins `specialize_module_load_attr_lock_held`'s 32-bit
`keys_version` and 16-bit `index` writes to `_LOAD_ATTR_MODULE`'s
`dict_version/2` and `index/1` reads. Its generic model includes module
`__getattr__` and overridden `tp_getattro` events. The keys-version contract
states exactly why a matching version preserves the cached name-to-index
mapping; uniqueness-to-generic-lookup is then proved in Rocq.

The fifth case is a shared proof for five method/nondescriptor variants:
`METHOD_WITH_VALUES`, `METHOD_NO_DICT`, `METHOD_LAZY_DICT`,
`NONDESCRIPTOR_WITH_VALUES`, and `NONDESCRIPTOR_NO_DICT`. A path-sensitive
source extractor follows the ternary `is_method` choices and the negative
edge of the `dictoffset == 0`/`else if` chain. It joins the physical
`_PyLoadMethodCache` fields `(type_version, keys_version|dict_offset, descr)`
to each rule's actual reads. The logical model distinguishes the method
two-result `(attr, self)` shape from the nondescriptor one-result shape and
records descriptor, user-code, and instance-lookup events on generic paths.
The remaining hybrid contract covers descriptor classification, borrowed
descriptor lifetime, instance layout, and recursive type-version invalidation.

The sixth case covers `LOAD_ATTR_CLASS` and
`LOAD_ATTR_CLASS_WITH_METACLASS_CHECK`. The construction certificate follows
`specialize_class_load_attr`: the immutable-metaclass path stores the class
version in `type_version`, while the mutable-metaclass path stores the
metaclass version there and the class version in the `keys_version` union
field. The model makes metaclass descriptor and user-code effects observable.
It also proves a counterexample showing that checking only the class version
is insufficient for the mutable-metaclass path. With these two rules, every
specialized `LOAD_ATTR` opcode in the pinned CPython revision has a checked
semantic backend.

Generate and check the case with:

```sh
make generate-cpython-load-attr CPYTHON_ROOT=/path/to/cpython
make check-cpython-load-attr CPYTHON_ROOT=/path/to/cpython
```

Reference counting, allocation failure, free-threaded mode, tracing,
Tier 2/JIT, and signals remain outside the current proof profile.
