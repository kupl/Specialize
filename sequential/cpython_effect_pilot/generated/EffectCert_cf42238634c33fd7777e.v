From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "e611b46483c48bcf0f74caf18d7f212260e02fabfd152564bae02bc9fa1af01c".
Definition query_sha256 : string := "cf42238634c33fd7777e662a87c8bbcb1650fc1ddfd1a92eaac7349efdae759b".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_integer_unsat :
  forall state : Z, state <= (0)%Z -> state > (1)%Z -> False.
Proof. intros; lia. Qed.
