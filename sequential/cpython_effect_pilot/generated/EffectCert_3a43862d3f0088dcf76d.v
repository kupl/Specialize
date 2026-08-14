From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "b277775bdeb08e9829208cbd5091783d50e995050fdb3ecb13fce3b2baac457a".
Definition query_sha256 : string := "3a43862d3f0088dcf76d56e3d5d8108495dd328396caa797262e298fb51a6d6a".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (257247002998338)%Z.
Definition cached_value : Z := (157408951103111)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
