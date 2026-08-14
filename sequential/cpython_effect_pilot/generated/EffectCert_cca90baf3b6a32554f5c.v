From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60074a93d69fe4c6ea07c00edb496628ccabf826f0aaaca58f17a0f8d845ac00".
Definition query_sha256 : string := "cca90baf3b6a32554f5c8e851859045be598aef95697b319ccc414fe3baea77b".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (272423332859158)%Z.
Definition cached_value : Z := (154833469135574)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
