From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4327609eacb6172196977b2eb6490effeb105a1c13ac258136784b6f1d440efd".
Definition query_sha256 : string := "2c2c0f9e152f84e6f95675f91a5e687da06838e6a81d04fd343092fc86c7f8be".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
