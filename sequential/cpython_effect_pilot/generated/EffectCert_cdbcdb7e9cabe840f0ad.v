From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "c002c9d2bd10b88ab0f288697cd1788c0ced5ad0eb27a541605efc9544e4a171".
Definition query_sha256 : string := "cdbcdb7e9cabe840f0adcb9f03d9253769de4606a0717a12f36f21ff77605c07".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
