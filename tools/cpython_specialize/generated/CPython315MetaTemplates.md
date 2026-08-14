# CPython specialization meta-template report

| Meta-template | Templates | Rules | Direct shared body | Family-specific body |
|---|---:|---:|---:|---:|
| `meta.pure-guarded-operation.v1` | 15 | 27 | 0 | 27 |
| `meta.versioned-cache-specialization.v1` | 9 | 17 | 0 | 17 |
| `meta.frame-entry-specialization.v1` | 8 | 11 | 0 | 9 |
| `meta.ordered-tagged-protocol-dispatch.v1` | 5 | 13 | 0 | 13 |

These four TODO3 groupings are retained as the pre-refactor baseline. They are no longer production proof selectors or generated-proof dependencies; Effect-IR goal synthesis now selects the common theorem.
