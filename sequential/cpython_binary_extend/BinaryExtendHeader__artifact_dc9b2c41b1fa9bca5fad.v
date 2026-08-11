From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_dc9b2c41b1fa9bca5fad.
Module BinaryExtendHdr.
  Import BinaryOpExtendConstructionExtracted__artifact_dc9b2c41b1fa9bca5fad.
  Definition run := fnsig "CPython.BINARY_OP_EXTEND.dispatch" (fntyp InstalledInput CPythonBinaryOpExtend.Outcome).
End BinaryExtendHdr.
