From CRIS.common Require Import CRIS.
From CRIS.cpython_load_super_attr Require Import LoadSuperAttr.
From CRIS.cpython_load_super_attr.generated Require Import
  LoadSuperAttrConstructionExtracted__artifact_e2c9a22ef88dc3ad967b.

Module LoadSuperAttrHdr.
  Import CPythonLoadSuperAttr LoadSuperAttrConstructionExtracted__artifact_e2c9a22ef88dc3ad967b.

  Definition attr :=
    fnsig "CPython.LOAD_SUPER_ATTR_ATTR.dispatch"
      (fntyp (InstalledInput SuperAttrPlain) Outcome).
  Definition method :=
    fnsig "CPython.LOAD_SUPER_ATTR_METHOD.dispatch_call_context"
      (fntyp (InstalledInput SuperAttrMethod) Outcome).
End LoadSuperAttrHdr.
