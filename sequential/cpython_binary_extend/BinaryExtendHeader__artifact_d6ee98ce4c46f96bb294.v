From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_d6ee98ce4c46f96bb294.
Module BinaryExtendHdr.
  Import BinaryOpExtendConstructionExtracted__artifact_d6ee98ce4c46f96bb294.
  Definition run := fnsig "CPython.BINARY_OP_EXTEND.dispatch" (fntyp InstalledInput CPythonBinaryOpExtend.Outcome).
End BinaryExtendHdr.
