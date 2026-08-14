From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "d944a32a8ff0710a3ea29d56b900e7fe7465e5afe5a0bb8e927cc79b4c5c5f5a".
Definition query_sha256 : string := "801fa2a9a01a2034955ebc7d215ca89bcdb4c2286d917e18853521a1ef401250".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition source_threshold : Z := (0)%Z.
Definition synthesized_witness : Z := (0)%Z.
Definition generic_observation (value : Z) : observation :=
  if Z.leb value source_threshold then observed_left else observed_right.
Definition specialized_observation (_ : Z) : observation := observed_right.

Theorem synthesized_counterexample_kernel_checked :
  generic_observation synthesized_witness <>
  specialized_observation synthesized_witness.
Proof. vm_compute. discriminate. Qed.
