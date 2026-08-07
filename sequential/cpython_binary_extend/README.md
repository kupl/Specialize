# CPython descriptor-driven binary specialization proof

This directory models and proves CPython 3.15.0b4's descriptor-driven
`BINARY_OP_EXTEND`. The source certificate joins the static descriptor table,
ordered `oparg` and guard-or-exact-type selection, `external_cache/4` pointer
write/read, generic `_PyEval_BinaryOps[oparg]` dispatch, the indirect descriptor
action, Python exception behavior, result assertions, and operand cleanup.

The automatic pipeline selects the rule with the name-independent
`binary.descriptor-table-dispatch.v1` template. The current 40-row table is an
approved trusted boundary identified by its semantic SHA-256 digest. Adding or
remapping a row therefore does not silently inherit the old proof: the run is
reported unsupported until the new helper/row correspondence is reviewed and
the template contract is updated. Opcode/uop alpha-renaming keeps the same
proof route, while descriptor, cache, guard, result-claim, effect, and contract
mutations fail closed.
