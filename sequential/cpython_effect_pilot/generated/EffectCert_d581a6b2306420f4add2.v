From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "8dc9694321ef8ca43e7b058bb68bba2df6e72c47a02eec1eba51b8e9c6d27984".
Definition query_sha256 : string := "d581a6b2306420f4add20387e9e6273dc78dbfabec88f6aab21c2089acc59f04".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (43140950808211)%Z.
Definition cached_value : Z := (129031479207534)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
