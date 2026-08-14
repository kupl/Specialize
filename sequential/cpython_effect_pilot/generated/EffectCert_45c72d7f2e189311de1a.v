From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "29b7e4beee3f0afff849ed2d0a2dd17eeaf08300b450bf6e2ad555a60b15ffa9".
Definition query_sha256 : string := "45c72d7f2e189311de1aff258436243d43b6649642876b6a7c951060273f3d8f".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (99519602712504)%Z.
Definition cached_value : Z := (61598587688654)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
