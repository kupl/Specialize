From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "1ffdca608cbef8418ff8e5e82ca6461092b6ce54303316d00c33cc252d85e166".
Definition query_sha256 : string := "0ac83c7a9e51f977dc2aac456f51a5ebbafb32f02e7a860c8e3df8f82cbd028c".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
