From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "bab997f0665ae691c15b7481c2581be523cfb433bc4dce8db34f30d29f77321c".
Definition query_sha256 : string := "31c16fdb04f6f94a1cc1e542094d4de75b6de12ad0d60aeb903d5591f8b8692d".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (171544961877164)%Z.
Definition cached_value : Z := (147945497210734)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
