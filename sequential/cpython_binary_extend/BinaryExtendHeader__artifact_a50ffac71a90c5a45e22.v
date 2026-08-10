From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_a50ffac71a90c5a45e22.
Module BinaryExtendHdr.
  Import BinaryOpExtendConstructionExtracted__artifact_a50ffac71a90c5a45e22.
  Definition run := fnsig "CPython.BINARY_OP_EXTEND.dispatch" (fntyp InstalledInput CPythonBinaryOpExtend.Outcome).
End BinaryExtendHdr.
