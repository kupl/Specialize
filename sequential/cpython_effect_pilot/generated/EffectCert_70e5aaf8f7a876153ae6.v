From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "4327609eacb6172196977b2eb6490effeb105a1c13ac258136784b6f1d440efd".
Definition query_sha256 : string := "70e5aaf8f7a876153ae6d3b235ac72a85e923737bf897935442e79cd7ce1c027".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (21740394217010)%Z.
Definition cached_value : Z := (127502708735324)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
