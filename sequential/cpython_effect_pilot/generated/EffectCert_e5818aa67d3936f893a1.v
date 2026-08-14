From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60074a93d69fe4c6ea07c00edb496628ccabf826f0aaaca58f17a0f8d845ac00".
Definition query_sha256 : string := "e5818aa67d3936f893a1239e00b141f9ba752c35b4351424d81caf8e2e15e622".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
