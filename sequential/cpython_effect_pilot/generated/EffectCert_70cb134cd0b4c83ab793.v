From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "bab997f0665ae691c15b7481c2581be523cfb433bc4dce8db34f30d29f77321c".
Definition query_sha256 : string := "70cb134cd0b4c83ab793ac82a25145c6a06693faf1e7d4940dd13af1dcff51d5".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (256020082058556)%Z.
Definition cached_value : Z := (64030458706348)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
