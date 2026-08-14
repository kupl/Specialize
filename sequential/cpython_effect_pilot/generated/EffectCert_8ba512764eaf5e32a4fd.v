From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "7f9a998c845a4de9e3fd699ed680ace8efa60a43b84d42206b44ad772a03b23a".
Definition query_sha256 : string := "8ba512764eaf5e32a4fd227498fea0396d193d6e706540b879a68c6a60068525".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (189927142925886)%Z.
Definition cached_value : Z := (71076243437451)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
