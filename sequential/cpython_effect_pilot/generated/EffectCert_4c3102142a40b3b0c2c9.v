From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "134cf438bd3a0711d65781bd95dab6169d755ad59fe92b39ef940ba4ea848c56".
Definition query_sha256 : string := "4c3102142a40b3b0c2c9b80ae50e8bc5cacf16257e56e20e152f79036ceb9c0f".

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
