From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_3dd786632cce53b2dd89.

Module UnicodeAddHdr.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_3dd786632cce53b2dd89.

  Definition plain :=
    fnsig "CPython.BINARY_OP_ADD_UNICODE.dispatch"
      (fntyp (InstalledInput UnicodeAddPlain) Outcome).
  Definition inplace :=
    fnsig "CPython.BINARY_OP_INPLACE_ADD_UNICODE.dispatch"
      (fntyp (InstalledInput UnicodeAddInplace) Outcome).
End UnicodeAddHdr.
