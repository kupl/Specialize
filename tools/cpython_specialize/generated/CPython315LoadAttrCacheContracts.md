# CPython 3.15 LOAD_ATTR minimal cache contract

The invariant contains only the installed version snapshot, location provenance, layout validity, and captured descriptor classification. Cached/generic outcome agreement remains a separate trusted action contract.

| Rule | Version | Location | Layout | Classification | Generic agreement |
|---|---|---|---|---|---|
| `LOAD_ATTR_CLASS` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_CLASS_WITH_METACLASS_CHECK` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_INSTANCE_VALUE` | derived | trusted | derived | derived | trusted |
| `LOAD_ATTR_METHOD_LAZY_DICT` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_METHOD_NO_DICT` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_METHOD_WITH_VALUES` | derived | trusted | derived | derived | trusted |
| `LOAD_ATTR_MODULE` | derived | derived | derived | not-applicable | trusted |
| `LOAD_ATTR_NONDESCRIPTOR_NO_DICT` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_NONDESCRIPTOR_WITH_VALUES` | derived | trusted | derived | derived | trusted |
| `LOAD_ATTR_PROPERTY` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_SLOT` | derived | derived | derived | derived | trusted |
| `LOAD_ATTR_WITH_HINT` | derived | derived | derived | derived | trusted |

## Invalidation boundary

- Type mutation: `derived`.
- Recursive subclass mutation: `derived`.
- Shared-key append: `derived` as an existing-index-preserving transition; owning-type version clearing is not required.
- Cached-slot invalidation: `derived`.
- Inline-layout invalidation: `derived`.
- Keys-version invalidation: `derived`.
- Exhaustive relevant-mutator coverage: `source-bound-certificate` (27 functions, 34 observed-field writes).
- Source-installed INSTANCE_VALUE and SLOT inputs contain no caller-provided `type_version_layout_contract`; cache soundness is derived from installer snapshots plus classified transitions.
- Free-threaded memory ordering is excluded from every instance.

The certificate is fail-closed: a new observed-field write outside a classified function, or a missing transition class, aborts generation.
