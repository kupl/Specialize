From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "a38900125f0b96e1116f945b3151bd313fc6676f0a8406fa2652be866bf12380".
Definition query_sha256 : string := "479d6daf241103c2e6336910f460f5082ec1c05e2bbaa0c8b57acf1d470decea".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_integer_unsat :
  forall state : Z, state <= (0)%Z -> state > (1)%Z -> False.
Proof. intros; lia. Qed.
