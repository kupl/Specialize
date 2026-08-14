From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "bab997f0665ae691c15b7481c2581be523cfb433bc4dce8db34f30d29f77321c".
Definition query_sha256 : string := "dbfc85f927023373fab046753ab4db07c561c0603f9fab38a0d01cb6549ddb27".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
