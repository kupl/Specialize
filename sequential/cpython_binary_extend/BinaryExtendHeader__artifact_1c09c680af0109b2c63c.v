From CRIS.common Require Import CRIS.
From CRIS.cpython_binary_extend Require Import BinaryOpExtend.
From CRIS.cpython_binary_extend.generated Require Import BinaryOpExtendConstructionExtracted__artifact_1c09c680af0109b2c63c.
Module BinaryExtendHdr.
  Import BinaryOpExtendConstructionExtracted__artifact_1c09c680af0109b2c63c.
  Definition run := fnsig "CPython.BINARY_OP_EXTEND.dispatch" (fntyp InstalledInput CPythonBinaryOpExtend.Outcome).
End BinaryExtendHdr.
