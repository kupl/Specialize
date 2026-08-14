From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4d33be4e2d230da97052e2515c559a954ab6087f9f6e8921e2a3fea7a0d9c640".
Definition query_sha256 : string := "0222ab6a30756218302e00a72560df5dd6a7330058da0448f870b3290b2d8a49".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (203165061656388)%Z.
Definition cached_value : Z := (31598277297462)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
