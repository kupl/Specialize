From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "7f9a998c845a4de9e3fd699ed680ace8efa60a43b84d42206b44ad772a03b23a".
Definition query_sha256 : string := "e002ea1e18c0cff24085330e8da6b5e7aa77953f0e314bd2c2a19ef6d5882da6".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
