From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted.
Module BinaryExtendHdr.
  Import CPythonBinaryOpExtend BinaryOpExtendConstructionExtracted.
  Definition run := fnsig "CPython.BINARY_OP_EXTEND.dispatch"
    (fntyp CertifiedInstalledInput outcome_relation).
End BinaryExtendHdr.
