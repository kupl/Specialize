From CRIS.common Require Import CRIS.
From CRIS.cpython_load_attr_callable Require Import LoadAttrCallable.

Module LoadAttrCallableHdr.
  Import CPythonLoadAttrCallable.

  Definition property :=
    fnsig "CPython.LOAD_ATTR_PROPERTY.dispatch"
      (fntyp (CertifiedInput KProperty) Outcome).
  Definition getattribute :=
    fnsig "CPython.LOAD_ATTR_GETATTRIBUTE_OVERRIDDEN.dispatch"
      (fntyp (CertifiedInput KGetAttribute) Outcome).
End LoadAttrCallableHdr.
