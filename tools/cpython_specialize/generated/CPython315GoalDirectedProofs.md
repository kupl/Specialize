# Goal-directed proof synthesis report

Report ID: `979943f614a657e0231948cadde7b50f6f136273deeb905f5df0618f4078bfa4`

| Metric | Before (leaf templates) | After (Effect IR goals) |
|---|---:|---:|
| Proof schemas | 38 | 2 |
| Singleton schemas | 11 | 0 |
| Normalized contract bundles | 51 | 45 |
| Manual semantic LOC | 756 | 65 |

The generic Python synthesis/lowering mechanism is 1074 nonblank LOC; it is reported separately from manually enumerated theorem semantics.

## Remaining proof schemas

- `proof-schema.conditional-dispatch.v1`: 89 rules; `CPythonSpecialization.conditional_contextual_refinement`. positive conditional refinement composes guard sufficiency, fast/generic agreement, and effect-free deoptimization

- `proof-schema.observation-refutation.v1`: 2 rules; `GoalDirectedRefutation.observation_difference`. a source-bound observation difference has opposite claim polarity and therefore cannot share the positive refinement conclusion

## Name-based bypass audit

Selector core: **passed**. No selector-core AST reads opcode, family, uop, helper, or exact contract ID fields.

Production repository: **passed**. Audited 219 Python sources; 79 concrete-name readers are exhaustively listed and none has proof-schema selection authority.

Goal construction authorities: `tools/cpython_specialize/templates/proof_synthesis.py`. Goal synthesis callers: `tools/cpython_specialize/templates/instantiate.py, tools/cpython_specialize/templates/pipeline.py`.

Reachable generated proofs: **passed** across 91 sources; legacy meta-template dependencies 0, positive proofs missing common obligations 0.

Leaf/name occurrences remain only in source extraction adapters, contract candidate extraction, generated evidence rendering, and the migration oracle; none selects `proof_schema_id` or the composition theorem.
