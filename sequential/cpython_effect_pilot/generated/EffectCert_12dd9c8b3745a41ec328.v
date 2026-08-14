From Stdlib Require Import ZArith Lia String.
Open Scope Z_scope.
Open Scope string_scope.

Definition certificate_backend_id : string := "typed-effect-rocq-reconstruction.v1".
Definition problem_sha256 : string := "d4fd14f53e3f025a6614fcd5c9e5a79cc78afae10b28014b00b8bcf4075af0d2".
Definition query_sha256 : string := "12dd9c8b3745a41ec328f5c5db527f51f20ff089cc3b32d5bc8144412c075ad6".

Inductive observation : Type :=
| observed_left
| observed_right
| observed_value (value : Z).

Theorem reconstructed_integer_unsat :
  forall state : Z, state <= (0)%Z -> state > (1)%Z -> False.
Proof. intros; lia. Qed.
