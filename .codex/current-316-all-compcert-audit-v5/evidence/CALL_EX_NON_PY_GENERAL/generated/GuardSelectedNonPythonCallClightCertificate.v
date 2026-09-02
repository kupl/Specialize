From compcert Require Import Clight ClightBigstep Globalenvs.
From CRISCompCert Require Import CompCertIdenticalActionObservation.
From ClightGenerated Require Import GuardSelectedNonPythonCallClight.

Definition extracted_guard_selected_non_python_call_globalenv : Clight.genv :=
  Clight.globalenv GuardSelectedNonPythonCallClight.prog.

Definition extracted_fast_guard_selected_non_python_call_function :
    Clight.function := GuardSelectedNonPythonCallClight.f__CRISFastNonPythonCallSelected.

Definition extracted_generic_guard_selected_non_python_call_function :
    Clight.function := GuardSelectedNonPythonCallClight.f__CRISGenericNonPythonCallSelected.

Theorem extracted_guard_selected_non_python_call_bodies_distinct :
  Clight.fn_body GuardSelectedNonPythonCallClight.f__CRISFastNonPythonCallSelected <> Clight.fn_body GuardSelectedNonPythonCallClight.f__CRISGenericNonPythonCallSelected.
Proof. unfold GuardSelectedNonPythonCallClight.f__CRISFastNonPythonCallSelected, GuardSelectedNonPythonCallClight.f__CRISGenericNonPythonCallSelected; simpl; discriminate. Qed.

Theorem extracted_guard_selected_non_python_call_projection :
  statement_execution_agreement
    (Clight.fn_body GuardSelectedNonPythonCallClight.f__CRISFastNonPythonCallSelected)
    (Clight.fn_body GuardSelectedNonPythonCallClight.f__CRISGenericNonPythonCallSelected).
Proof.
  unfold GuardSelectedNonPythonCallClight.f__CRISFastNonPythonCallSelected, GuardSelectedNonPythonCallClight.f__CRISGenericNonPythonCallSelected; simpl.
  apply constant_false_branch_execution_agreement.
Qed.

Theorem extracted_fast_guard_selected_non_python_call_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_non_python_call_globalenv
      GuardSelectedNonPythonCallClight.__CRISFastNonPythonCallSelected =
        Some block /\
    Genv.find_def extracted_guard_selected_non_python_call_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedNonPythonCallClight.f__CRISFastNonPythonCallSelected)).
Proof.
  unfold extracted_guard_selected_non_python_call_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Theorem extracted_generic_guard_selected_non_python_call_globalenv_binding :
  exists block,
    Genv.find_symbol extracted_guard_selected_non_python_call_globalenv
      GuardSelectedNonPythonCallClight.__CRISGenericNonPythonCallSelected =
        Some block /\
    Genv.find_def extracted_guard_selected_non_python_call_globalenv block =
      Some (AST.Gfun (Ctypes.Internal GuardSelectedNonPythonCallClight.f__CRISGenericNonPythonCallSelected)).
Proof.
  unfold extracted_guard_selected_non_python_call_globalenv.
  apply Genv.find_def_symbol. reflexivity.
Qed.

Definition extracted_guard_selected_non_python_call_execution_agreement :=
  extracted_guard_selected_non_python_call_projection.

Print Assumptions extracted_guard_selected_non_python_call_bodies_distinct.
Print Assumptions extracted_guard_selected_non_python_call_projection.
Print Assumptions
  extracted_fast_guard_selected_non_python_call_globalenv_binding.
Print Assumptions
  extracted_generic_guard_selected_non_python_call_globalenv_binding.
Print Assumptions
  extracted_guard_selected_non_python_call_execution_agreement.
