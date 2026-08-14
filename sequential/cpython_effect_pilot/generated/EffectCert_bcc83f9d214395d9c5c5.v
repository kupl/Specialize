From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "6afa0cf5d45360667bc2a4bb35c46e305357925369453a117606db4b2b41fd95".
Definition query_sha256 : string := "bcc83f9d214395d9c5c5081f5360c17f8e05ec20adced79f52031b6831da687b".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
