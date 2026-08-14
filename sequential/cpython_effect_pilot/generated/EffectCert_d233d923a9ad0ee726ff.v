From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "8e830e0116dd2ed658746b1347de31dc0b57abee0c1c5721d0a97e968bd74762".
Definition query_sha256 : string := "d233d923a9ad0ee726ffc26f23ead13c1ca3a4374b163583805ef3a5c7324f23".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_guarded_cache_unsat :
  forall current_version cached_version : Z,
    current_version = cached_version ->
    current_version <> cached_version -> False.
Proof. intros; congruence. Qed.
