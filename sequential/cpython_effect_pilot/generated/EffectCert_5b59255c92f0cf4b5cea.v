From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "b277775bdeb08e9829208cbd5091783d50e995050fdb3ecb13fce3b2baac457a".
Definition query_sha256 : string := "5b59255c92f0cf4b5cea972c13a488747980b4da774d19d66ca60a77e2d4b3bd".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
