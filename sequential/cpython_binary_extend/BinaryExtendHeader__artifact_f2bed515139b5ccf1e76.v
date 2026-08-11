From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_f2bed515139b5ccf1e76.
Module BinaryExtendHdr.
  Import BinaryOpExtendConstructionExtracted__artifact_f2bed515139b5ccf1e76.
  Definition run := fnsig "CPython.BINARY_OP_EXTEND.dispatch" (fntyp InstalledInput CPythonBinaryOpExtend.Outcome).
End BinaryExtendHdr.
