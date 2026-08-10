From CRIS.common Require Import CRIS.
From CRIS.cpython_load_global Require Import LoadGlobal.
From CRIS.cpython_load_global.generated Require Import
  LoadGlobalConstructionExtracted__artifact_6a4c1e9c8c6a2c0bac29.

Module LoadGlobalHdr.
  Import CPythonLoadGlobal LoadGlobalConstructionExtracted__artifact_6a4c1e9c8c6a2c0bac29.

  Definition module :=
    fnsig "CPython.LOAD_GLOBAL_MODULE.dispatch"
      (fntyp (InstalledInput LoadModule) Outcome).
  Definition builtin :=
    fnsig "CPython.LOAD_GLOBAL_BUILTIN.dispatch"
      (fntyp (InstalledInput LoadBuiltin) Outcome).
End LoadGlobalHdr.
