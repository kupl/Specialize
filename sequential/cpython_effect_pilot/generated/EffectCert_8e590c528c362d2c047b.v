From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60074a93d69fe4c6ea07c00edb496628ccabf826f0aaaca58f17a0f8d845ac00".
Definition query_sha256 : string := "8e590c528c362d2c047be4a5e53773d25f2df9f5cdd82127793160562d49087b".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (249354694730151)%Z.
Definition cached_value : Z := (130949834783720)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
