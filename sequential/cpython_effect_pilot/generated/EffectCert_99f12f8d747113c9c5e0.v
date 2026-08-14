From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "b277775bdeb08e9829208cbd5091783d50e995050fdb3ecb13fce3b2baac457a".
Definition query_sha256 : string := "99f12f8d747113c9c5e0a4a4bda47f18c4e501e66e68a8d0418685dd9f2fe9ea".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Definition generic_value : Z := (116934660506817)%Z.
Definition cached_value : Z := (85092360569180)%Z.

Theorem synthesized_cache_counterexample_kernel_checked :
  observed_value generic_value <> observed_value cached_value.
Proof. vm_compute. discriminate. Qed.
