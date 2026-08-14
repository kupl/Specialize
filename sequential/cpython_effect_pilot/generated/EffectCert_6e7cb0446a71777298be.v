From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "b5e529c7cfd453d03a1b3844a29e191ea52f064484c4d913c7b68475fbf39073".
Definition query_sha256 : string := "6e7cb0446a71777298be00a3d28b0f05b98d7c8c46ea3906aeb0c720031285a8".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
