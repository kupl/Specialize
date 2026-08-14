From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "29b7e4beee3f0afff849ed2d0a2dd17eeaf08300b450bf6e2ad555a60b15ffa9".
Definition query_sha256 : string := "2e7566719eb69c75d8d4a5f75cb7c10574f32a1567125e7be93f1585944349ed".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (247700441477457)%Z.
Definition cached_value : Z := (6731278820997)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
