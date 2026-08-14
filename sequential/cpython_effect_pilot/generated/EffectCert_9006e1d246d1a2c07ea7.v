From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "29b7e4beee3f0afff849ed2d0a2dd17eeaf08300b450bf6e2ad555a60b15ffa9".
Definition query_sha256 : string := "9006e1d246d1a2c07ea7cff16157326186bee57bd3a4cee52eaad5aff7da253e".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
