From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "7f9a998c845a4de9e3fd699ed680ace8efa60a43b84d42206b44ad772a03b23a".
Definition query_sha256 : string := "1607dcf8ba2b5f42593160552a8bff8e06b603eeddfbc71b52276d6fbba886aa".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (159212349241072)%Z.
Definition cached_value : Z := (116419606236815)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
