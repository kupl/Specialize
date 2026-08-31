From CRIS.common Require Import CRIS.
From CRIS.cpython_unicode_add Require Import UnicodeAdd.
From CRIS.cpython_unicode_add.generated Require Import
  UnicodeAddConstructionExtracted__artifact_9d2709ea7b24fd5e3dc6.

Module UnicodeAddHdr.
  Import CPythonUnicodeAdd UnicodeAddConstructionExtracted__artifact_9d2709ea7b24fd5e3dc6.

  Definition plain :=
    fnsig "CPython.BINARY_OP_ADD_UNICODE.dispatch"
      (fntyp (InstalledInput UnicodeAddPlain) Outcome).
  Definition inplace :=
    fnsig "CPython.BINARY_OP_INPLACE_ADD_UNICODE.dispatch"
      (fntyp (InstalledInput UnicodeAddInplace) Outcome).
End UnicodeAddHdr.
