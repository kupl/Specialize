From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4d33be4e2d230da97052e2515c559a954ab6087f9f6e8921e2a3fea7a0d9c640".
Definition query_sha256 : string := "a9bcc80aaa6bdaefa38a5ac7e256db330540f389aafce55e2a6c606ff4ef8c0f".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (244479368998963)%Z.
Definition cached_value : Z := (169468437801332)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
