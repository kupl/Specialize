From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "e200509d41d2156931354d52a7a2a982ed15bd182a6239dc0c474a96022c984f".
Definition query_sha256 : string := "a3d426560cca3c54b0d53b8e5e1c72de6bfdc3c6903eef23cf656ff3d2ad35ae".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (256148675702726)%Z.
Definition cached_value : Z := (182049711377620)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
