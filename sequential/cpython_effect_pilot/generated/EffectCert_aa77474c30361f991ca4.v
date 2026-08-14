From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "8dcff4502c930446240192fc13da627b272471965201b7706c8b15dd7dcb271b".
Definition query_sha256 : string := "aa77474c30361f991ca4d46732d1d654928e1b7cd36655b58148f2e1e95f3e83".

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
