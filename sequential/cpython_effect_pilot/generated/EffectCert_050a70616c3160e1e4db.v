From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4327609eacb6172196977b2eb6490effeb105a1c13ac258136784b6f1d440efd".
Definition query_sha256 : string := "050a70616c3160e1e4db0c8ba26c071e1347a13ac3d31099ff36327bb583b56c".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (193036228638720)%Z.
Definition cached_value : Z := (56328872584476)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
