From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "8dc9694321ef8ca43e7b058bb68bba2df6e72c47a02eec1eba51b8e9c6d27984".
Definition query_sha256 : string := "9ab49cd798a090fe747d4eef1d3721bfd4943d0c7b646ad0bb771564c8fe4a41".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
