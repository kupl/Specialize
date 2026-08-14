From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "e200509d41d2156931354d52a7a2a982ed15bd182a6239dc0c474a96022c984f".
Definition query_sha256 : string := "9ed06155d57b04245bd7140068fdcf4ba2020f57ff1c45ed2b883c3526aa3450".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
