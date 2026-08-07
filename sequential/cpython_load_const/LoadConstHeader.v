From CRIS.common Require Import CRIS.
From CRIS.cpython_load_const Require Import LoadConst.

Module LoadConstHdr.
  Import CPythonLoadConst.

  Definition run_immortal :=
    fnsig "CPython.LOAD_CONST.immortal" (fntyp State Outcome).
  Definition run_mortal :=
    fnsig "CPython.LOAD_CONST.mortal" (fntyp State Outcome).
End LoadConstHdr.
