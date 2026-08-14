From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "60e601bc75dd97e78a63776d86ea5fba336d845caf7ae2b88f7ecb204451504d".
Definition query_sha256 : string := "56e4895833009f91e4994beae59f1fdcbc10aafd8f01860928e99177092b8b9c".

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
