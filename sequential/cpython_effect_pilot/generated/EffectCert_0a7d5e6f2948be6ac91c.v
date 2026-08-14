From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "e200509d41d2156931354d52a7a2a982ed15bd182a6239dc0c474a96022c984f".
Definition query_sha256 : string := "0a7d5e6f2948be6ac91c614be7cb7b960c4adb2e3697b9d3a5116ab453b8655b".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (3528787511315)%Z.
Definition cached_value : Z := (240462940743968)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
