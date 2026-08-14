From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4d33be4e2d230da97052e2515c559a954ab6087f9f6e8921e2a3fea7a0d9c640".
Definition query_sha256 : string := "6e3b6e8d8e1de3566e4f9501a9217bc10853c8329b4589f6911062c5e74f7c85".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
