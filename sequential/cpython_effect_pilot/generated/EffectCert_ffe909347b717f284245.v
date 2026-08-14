From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "29b7e4beee3f0afff849ed2d0a2dd17eeaf08300b450bf6e2ad555a60b15ffa9".
Definition query_sha256 : string := "ffe909347b717f284245b8e2af673319ad884fbfb359f4c01cef9a3314d34e46".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (104146970542525)%Z.
Definition cached_value : Z := (266428673225807)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
