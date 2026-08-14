From CRIS.common Require Import CRIS.
From CRIS.cpython_to_bool Require Import ToBool.
From CRIS.cpython_to_bool.generated Require Import
  ToBoolAlwaysTrueConstructionExtracted__artifact_8f6cd0713b3b11b42518.

Module ToBoolHdr.
  Import CPythonToBool.

  Definition always_true :=
    fnsig "CPython.TO_BOOL_ALWAYS_TRUE.dispatch"
      (fntyp ToBoolAlwaysTrueConstructionExtracted__artifact_8f6cd0713b3b11b42518.InstalledInput Outcome).

  Definition bool :=
    fnsig "CPython.TO_BOOL_BOOL.dispatch" (fntyp State Outcome).
  Definition int :=
    fnsig "CPython.TO_BOOL_INT.dispatch" (fntyp State Outcome).
  Definition list :=
    fnsig "CPython.TO_BOOL_LIST.dispatch" (fntyp State Outcome).
  Definition none :=
    fnsig "CPython.TO_BOOL_NONE.dispatch" (fntyp State Outcome).
  Definition string :=
    fnsig "CPython.TO_BOOL_STR.dispatch" (fntyp State Outcome).
End ToBoolHdr.
