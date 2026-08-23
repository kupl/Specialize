# Semantic-atom adapter synthesis

The production adapter boundary is `effect-ir.semantic-atoms.v1`.  An
adapter does not choose a proof theorem.  `ProofEffectIR` first determines the
typed obligations and goal-directed proof schema; semantic binding then
certifies that the extracted source facts have reviewed meanings.

```text
SpecializationRule
  -> NormalizedRule
  -> TypedLayoutIR + ProofEffectIR
  -> three-production Typed Effect Grammar
       - reviewed helper transition
       - direct transition
       - stateful transition
  -> GoalDirectedProof
  -> extracted SemanticAtom values
  -> one reviewed AtomicContractCatalog
       - stateful/direct semantic scopes
       - exact/pattern source primitive bindings
       - non-call/dataflow source evidence bindings
  -> independently reviewed AtomicSemanticContract values
  -> SemanticBindingIR
  -> source-assembled StructuralProofBlueprint
  -> reviewed StructuralRendererCapability
  -> Rocq kernel
```

Atoms are canonical and content-addressed.  Current kinds cover guards,
action preconditions and primitives, action shape, generic and selector
operations, deopt, stack, purity, runtime effects, exits, construction,
installer, producer/consumer, stability, execution, counters, cache, frames,
and observations.  The binding certificate records both sides of every edge
and is itself bound to the `ProofEffectIR` hash.

## Three composition paths

Helper-backed operations split one reviewed `HelperSemanticContract` into
guard, action, generic, deopt, stack, runtime, and exit atoms.  Binding is
exact and multiplicity-sensitive.  A new helper still needs a human-reviewed
contract; neither its operation nor its Rocq meaning is guessed from its C
name.

Direct transitions such as float binary operations, truthiness, comparisons,
direct subscripts, and unpacking bind their extracted atoms against the same
common catalog used by stateful transitions.  There is no direct leaf-contract
registry in the production API.  In particular, truthiness requirements come from the reviewed
truth action and predicate catalogs, not by copying the extracted rule back
into its expected contract.

Fast-action assertions use a shared, reviewed action-precondition catalog.
The source assertion is classified as a guard-, contract-, or source-
established domain fact and then emitted as an independent atom.  The catalog
does not select an adapter or proof schema, and it does not manufacture a
contract from the current rule.  An unrecognized assertion remains
`action-precondition/unresolved` and is rejected inside the selected scope.

Stateful CALL/cache/iterator/control transitions split installer,
producer/consumer, stability, and execution protocols into canonical atomic
components.  The extractor's source-effect atoms and frontier contracts are
content-bound to the normalized rule.  The independently bound components,
construction/selector operations, action shape, and observation then assemble
a `StructuralProofBlueprint`.  A renderer capability is eligible only when it
can render those independently established facts; it cannot add a protocol
atom or choose a proof schema.  Every source occurrence is represented in
`SemanticBindingIR`, and an atom absent from the same reviewed atomic catalog is
rejected.

SourceEffectIR also consumes this catalog.  A direct callee spelling is
resolved by an exact entry or a declarative prefix/suffix/contains pattern.
Non-call effects such as opcode installation and cache layout, and def-use
facts such as an indirect iterator dispatch, resolve stable source-evidence
binding IDs.  The extractor contains only the structural recognition rule;
effect kind, observability, and reviewed meaning live in the catalog.  Unknown
source primitives and unknown bindings remain unreviewed and fail closed.

Ordered selector protocols are represented as route trees.  The validator
checks every source route against the reviewed order and rejects sibling
control-transfer routes that collapse onto the same independently extracted
classification.  Cleanup is recognized from RuleIR stack/cache effects rather
than from a spelling such as `POP_TOP`; alpha-renaming a cleanup uop therefore
does not change its meaning.  Predicate classifiers likewise require the
reviewed canonical condition instead of accepting a helper-name substring.

Capability scoping remains intentional.  Globally mixing, for example, a CALL
frame-entry atom with an unrelated cache theorem would create a syntactically
complete but unproved transition.  The scope is now determined by the source
operations and renderer/model capability, not by finding an exact six-field
profile.  New semantic behavior still needs a reviewed atomic contract or Rocq
model; similarly named atoms are never sufficient.

Construction-level and selector-level operations are separate facts.  For
example, a unicode construction can retain its construction observation while
the selector operation records `add`.  This prevents one layer from silently
overwriting the other during normalization.

## One common catalog

`reviewed_atomic_catalog.json` is the sole runtime atomic-semantic registry.
Its 1,185 materialized entries are instances of 27 parameterized semantic
schemas; 182 of the instances are source primitives.  Repeated scope,
protocol, offset, role, and effect values are instance arguments rather than
duplicated semantic records.  Thirteen declarative source-spelling patterns
and eighteen non-call/dataflow bindings are part of the same content-addressed
object.  Schema parameter kinds and values are validated fail-closed, and the
schemas, instances, patterns, and full catalog carry validated identities.

The old stateful and direct leaf-contract default collections and their public
pipeline parameters have been removed.  `build_proof_plan` and
`instantiate_rocq` accept one `atomic_contract_catalog` argument, and pass that
same object to either synthesis path.  SourceEffectIR imports the same default
object.  A malformed catalog, duplicate semantic key, missing required atom,
or unknown source binding is rejected rather than falling back to a leaf
record.

## What remains renderer-specific

The common typed layout grammar validates macro/uop roles, stack ownership,
cache widths, cleanup placement, action arity, and guard offsets without an
opcode, family, helper, or renderer table.  The typed effect grammar then
chooses exactly one of three semantic productions.  Only after both parses do
49 compact renderer terminals route the result to a Rocq backend: 2 helper,
11 direct, and 36 structural terminals.  These terminals contain no copied
guard, action, stack, cache, runtime-effect, or exact-layout profile.  They
carry only renderer identity and small constructor-binding cases.

`MacroEffectIR` is the semantic layout boundary.  It composes all members into
one symbolic input/output stack extent and one sorted cache-read footprint.
The action/cleanup realization remains in a separate source-witness hash, so a
cases-generator refactor can preserve meaning without weakening cache safety.
There are 33 reviewed macro-effect instances.  Forty-six direct/stateful
renderer capabilities reference 44 content-addressed semantic scopes, and no
scope contains a renderer terminal ID.

Renderer/model capabilities remain domain-specific because different Rocq
models expose different constructors and state spaces.  They can constrain a
small typed layout property and connect an already assembled blueprint to its
reviewed model, but cannot select `GoalDirectedProof`, add semantic atoms, or
require an exact source-variant/profile match.  When an existing renderer
needs only known atoms, the contract bundle is generated from the source-bound
blueprint.

Structural automatic adapters use wire schema version 3.  The serialized
`semantic_profile_id` key is retained for compatibility, but its value is the
content-addressed blueprint id and is exposed in code as `blueprint_id`; it is
not a selected leaf-profile identity.

`build_proof_plan` and `instantiate_rocq` contain no leaf-contract parameter or
call to the legacy leaf matcher.  If helper, structural, and direct atomic
synthesis all fail, the rule is reported as unsupported and Rocq generation
fails closed.  The public compatibility `match_rule` API now reparses through
the typed effect grammar.  The old leaf matcher module is historical code used
only by explicitly importing legacy analyses.

The typed layout/effect grammar has also been checked end-to-end in isolated
source-analysis and Rocq environments.  CPython 3.14 commit
`8ece4da730f21e7fb1bf1f14fb0c66ba7f7cec9d` produced 84/84 successful
extractions, 84/84 unique typed matches, 83 refinement certificates plus one
refutation certificate, and 84/84 kernel-accepted artifacts (run
`80fbac2bc191ae90e6aeed4198953c2bf9cc2eadf1479af8097f11975bd72faa`).
CPython 3.15 commit `10c48a93598883bc8882909f9d5f56f99f9d2c38`
produced 91/91 successful extractions, 91/91 unique typed matches, 89
refinement certificates plus two refutation certificates, and 91/91
kernel-accepted artifacts (run
`1ca9f6df6037a9ffe231af801be015d48af0a73ed49d856ec2958ba50592fc60`).
CPython 3.16 commit `cd98657f0a8767e44c1db40dadedb5e278f7bdac`
produced 91/91 successful extractions, 91/91 unique typed matches, 89
refinement certificates plus two refutation certificates, and 91/91
kernel-accepted artifacts (run
`dec961346a81518e80529881bdd75cbd41b9c9ae5cd93d48f45d5573a74acf92`).
Selection and kernel results remain separate fields; kernel success is never
inferred from selection, and a fresh whole-inventory audit is still required
after any grammar, catalog, source, or model change.

## Trust boundary and extension rule

Automatic work includes source extraction, atom construction, contract
binding, adapter record generation, proof-obligation wiring, renderer
invocation, and kernel submission.  Human-reviewed inputs still include C
helper semantics, large stateful transition meanings, observation models, and
their Rocq soundness lemmas. Extracted generic-path evidence binds a source
route to those lemmas but does not automatically derive the Rocq family/model
semantics.

A source-only variation that uses known atoms inside an existing renderer
capability assembles a new blueprint automatically; no leaf profile is added.
A genuinely new semantic atom, an unsupported renderer/model operation, an
unknown assertion, or a new observable effect is rejected until its
contract/model is reviewed.  This is the intended generalization boundary:
reuse is by independently named meaning, while new meaning remains
fail-closed.
