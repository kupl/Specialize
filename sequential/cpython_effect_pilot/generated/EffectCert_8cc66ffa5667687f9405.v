From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "d944a32a8ff0710a3ea29d56b900e7fe7465e5afe5a0bb8e927cc79b4c5c5f5a".
Definition query_sha256 : string := "8cc66ffa5667687f940516b458e78b6d2d87ed4ad01b534599122dcca6df14aa".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
