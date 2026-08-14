From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60e601bc75dd97e78a63776d86ea5fba336d845caf7ae2b88f7ecb204451504d".
Definition query_sha256 : string := "d27338965f4afe8b8d5450f5e1e8c5a3465b87df2309d5e6a6e761b86ca463ff".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
