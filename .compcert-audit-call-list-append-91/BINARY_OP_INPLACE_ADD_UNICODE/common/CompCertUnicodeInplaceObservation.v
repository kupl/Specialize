From Stdlib Require Import Bool List ZArith Lia.
From compcert Require Import AST Clight ClightBigstep Cop Ctypes Ctypesdefs
  Errors Events Globalenvs Integers Memory Maps Values.

(** A source-normalized in-place Unicode observation keeps the append-only
    resize/reuse decision in the fast Clight body.  The selected concat body
    has no such branch.  These definitions state exactly the small execution
    relation needed to erase that private strategy without identifying the two
    functions syntactically. *)
Definition normal_temp_preserving
    (identifier : ident) (statement : Clight.statement) : Prop :=
  forall function_entry ge environment temporary_environment memory trace
    final_temporary_environment final_memory,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory statement trace
      final_temporary_environment final_memory ClightBigstep.Out_normal ->
    final_temporary_environment ! identifier =
      temporary_environment ! identifier.

Lemma skip_normal_temp_preserving :
  forall identifier,
    normal_temp_preserving identifier Clight.Sskip.
Proof.
  intros identifier function_entry ge environment temporary_environment
    memory trace final_temporary_environment final_memory Hexec.
  inversion Hexec; subst; reflexivity.
Qed.

Lemma return_normal_temp_preserving :
  forall identifier result,
    normal_temp_preserving identifier (Clight.Sreturn result).
Proof.
  intros identifier result function_entry ge environment
    temporary_environment memory trace final_temporary_environment
    final_memory Hexec.
  inversion Hexec.
Qed.

Lemma if_normal_temp_preserving :
  forall identifier condition if_true if_false,
    normal_temp_preserving identifier if_true ->
    normal_temp_preserving identifier if_false ->
    normal_temp_preserving identifier
      (Clight.Sifthenelse condition if_true if_false).
Proof.
  intros identifier condition if_true if_false Htrue Hfalse
    function_entry ge environment temporary_environment memory trace
    final_temporary_environment final_memory Hexec.
  inversion Hexec; subst.
  destruct b.
  - eapply Htrue; eassumption.
  - eapply Hfalse; eassumption.
Qed.

Definition statement_execution_agreement_under_boolean_temp
    (identifier : ident) (left right : Clight.statement) : Prop :=
  forall value,
    value = Integers.Int.zero \/ value = Integers.Int.one ->
    forall function_entry ge environment temporary_environment
      initial_memory trace final_temporary_environment final_memory outcome,
      temporary_environment ! identifier = Some (Values.Vint value) ->
      (ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory left trace
        final_temporary_environment final_memory outcome <->
       ClightBigstep.exec_stmt function_entry ge environment
        temporary_environment initial_memory right trace
        final_temporary_environment final_memory outcome).

Definition statement_execution_agreement
    (left right : Clight.statement) : Prop :=
  forall function_entry ge environment temporary_environment
    initial_memory trace final_temporary_environment final_memory outcome,
    (ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory left trace
      final_temporary_environment final_memory outcome <->
     ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory right trace
      final_temporary_environment final_memory outcome).

Lemma statement_execution_agreement_refl :
  forall statement,
    statement_execution_agreement statement statement.
Proof. intros statement; unfold statement_execution_agreement; tauto. Qed.

(** A typed character-copy cell is the exact Clight shape emitted for one
    assignment in [_PyUnicode_CONVERT_BYTES]: read through the source
    pointer, perform C's integer cast, then write through the destination
    pointer.  The theorem is independent of Unicode kinds and therefore
    supports every generated 1/2/4-byte source/destination instantiation.

    Importantly, [loaded], [stored], and [final_memory] are not logical
    stand-ins for C values.  The premises are CompCert's actual [Mem.load],
    [sem_cast], and [Mem.store] judgments, and the conclusion is an actual
    Clight big-step execution. *)
Definition unicode_copy_cell_body
    (to_identifier from_identifier temporary_identifier : ident)
    (source_type destination_type : type) : Clight.statement :=
  Clight.Ssequence
    (Clight.Sset temporary_identifier
      (Clight.Ederef
        (Clight.Etempvar from_identifier
          (Tpointer source_type noattr))
        source_type))
    (Clight.Sassign
      (Clight.Ederef
        (Clight.Etempvar to_identifier
          (Tpointer destination_type noattr))
        destination_type)
      (Clight.Etempvar temporary_identifier source_type)).

Theorem unicode_copy_cell_executes_load_cast_store :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (memory : Memory.Mem.mem)
    (to_identifier from_identifier temporary_identifier : ident)
    (source_type destination_type : type)
    (source_chunk destination_chunk : memory_chunk)
    (source_block destination_block : block)
    (source_offset destination_offset : Integers.ptrofs)
    (loaded stored : Values.val) (final_memory : Memory.Mem.mem),
    to_identifier <> temporary_identifier ->
    temporary_environment ! from_identifier =
      Some (Values.Vptr source_block source_offset) ->
    temporary_environment ! to_identifier =
      Some (Values.Vptr destination_block destination_offset) ->
    access_mode source_type = By_value source_chunk ->
    access_mode destination_type = By_value destination_chunk ->
    Memory.Mem.load source_chunk memory source_block
      (Integers.Ptrofs.unsigned source_offset) = Some loaded ->
    Cop.sem_cast loaded source_type destination_type memory = Some stored ->
    Memory.Mem.store destination_chunk memory destination_block
      (Integers.Ptrofs.unsigned destination_offset) stored =
      Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (unicode_copy_cell_body
        to_identifier from_identifier temporary_identifier
        source_type destination_type)
      Events.E0
      (PTree.set temporary_identifier loaded temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros to_identifier from_identifier temporary_identifier.
  intros source_type destination_type source_chunk destination_chunk.
  intros source_block destination_block source_offset destination_offset.
  intros loaded stored final_memory Hto_temporary Hfrom Hto.
  intros Hsource_mode Hdestination_mode Hload Hcast Hstore.
  unfold unicode_copy_cell_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := PTree.set temporary_identifier loaded
           temporary_environment)
         (m1 := memory).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Elvalue.
    + apply Clight.eval_Ederef.
      apply Clight.eval_Etempvar.
      exact Hfrom.
    + eapply Clight.deref_loc_value.
      * exact Hsource_mode.
      * exact Hload.
  - eapply ClightBigstep.exec_Sassign.
    + apply Clight.eval_Ederef.
      apply Clight.eval_Etempvar.
      rewrite PTree.gso.
      * exact Hto.
      * exact Hto_temporary.
    + apply Clight.eval_Etempvar.
      apply PTree.gss.
    + exact Hcast.
    + eapply Clight.assign_loc_value.
      * exact Hdestination_mode.
      * exact Hstore.
Qed.

(** One indexed character copy uses the same pointer arithmetic that Clight
    emits for [to[destination_index] = from[source_index]].  The pointer
    results are not invented logical addresses: both are required to follow
    from CompCert's [sem_binary_operation] for C pointer addition. *)
Definition unicode_indexed_offset
    (ge : Clight.genv) (element_type : type)
    (base_offset : Integers.ptrofs) (index : Integers.Int.int) :
    Integers.ptrofs :=
  Integers.Ptrofs.add base_offset
    (Integers.Ptrofs.mul
      (Integers.Ptrofs.repr (sizeof ge element_type))
      (Cop.ptrofs_of_int Signed index)).

Lemma unicode_pointer_add_index :
  forall (ge : Clight.genv) memory element_type
    base_block base_offset index,
    Cop.sem_binary_operation ge Cop.Oadd
      (Values.Vptr base_block base_offset)
      (Tpointer element_type noattr)
      (Values.Vint index) tint memory =
    Some (Values.Vptr base_block
      (unicode_indexed_offset ge element_type base_offset index)).
Proof. reflexivity. Qed.

Definition unicode_copy_indexed_cell_body
    (to_identifier from_identifier temporary_identifier : ident)
    (source_index destination_index : Integers.Int.int)
    (source_type destination_type : type) : Clight.statement :=
  Clight.Ssequence
    (Clight.Sset temporary_identifier
      (Clight.Ederef
        (Clight.Ebinop Cop.Oadd
          (Clight.Etempvar from_identifier
            (Tpointer source_type noattr))
          (Clight.Econst_int source_index tint)
          (Tpointer source_type noattr))
        source_type))
    (Clight.Sassign
      (Clight.Ederef
        (Clight.Ebinop Cop.Oadd
          (Clight.Etempvar to_identifier
            (Tpointer destination_type noattr))
          (Clight.Econst_int destination_index tint)
          (Tpointer destination_type noattr))
        destination_type)
      (Clight.Etempvar temporary_identifier source_type)).

Theorem unicode_copy_indexed_cell_executes_load_cast_store :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (memory : Memory.Mem.mem)
    (to_identifier from_identifier temporary_identifier : ident)
    (source_index destination_index : Integers.Int.int)
    (source_type destination_type : type)
    (source_chunk destination_chunk : memory_chunk)
    (source_base_block destination_base_block : block)
    (source_base_offset destination_base_offset : Integers.ptrofs)
    (loaded stored : Values.val) (final_memory : Memory.Mem.mem),
    to_identifier <> temporary_identifier ->
    temporary_environment ! from_identifier =
      Some (Values.Vptr source_base_block source_base_offset) ->
    temporary_environment ! to_identifier =
      Some (Values.Vptr destination_base_block destination_base_offset) ->
    access_mode source_type = By_value source_chunk ->
    access_mode destination_type = By_value destination_chunk ->
    Memory.Mem.load source_chunk memory source_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge source_type
          source_base_offset source_index)) = Some loaded ->
    Cop.sem_cast loaded source_type destination_type memory = Some stored ->
    Memory.Mem.store destination_chunk memory destination_base_block
      (Integers.Ptrofs.unsigned
        (unicode_indexed_offset ge destination_type
          destination_base_offset destination_index)) stored =
      Some final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary_identifier
        source_index destination_index source_type destination_type)
      Events.E0
      (PTree.set temporary_identifier loaded temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros to_identifier from_identifier temporary_identifier.
  intros source_index destination_index source_type destination_type.
  intros source_chunk destination_chunk.
  intros source_base_block destination_base_block.
  intros source_base_offset destination_base_offset.
  intros loaded stored final_memory.
  intros Hto_temporary Hfrom Hto.
  intros Hsource_mode Hdestination_mode Hload Hcast Hstore.
  unfold unicode_copy_indexed_cell_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := PTree.set temporary_identifier loaded
           temporary_environment)
         (m1 := memory).
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Elvalue.
    + apply Clight.eval_Ederef.
      eapply Clight.eval_Ebinop.
      * apply Clight.eval_Etempvar. exact Hfrom.
      * apply Clight.eval_Econst_int.
      * apply unicode_pointer_add_index.
    + eapply Clight.deref_loc_value.
      * exact Hsource_mode.
      * exact Hload.
  - eapply ClightBigstep.exec_Sassign.
    + apply Clight.eval_Ederef.
      eapply Clight.eval_Ebinop.
      * apply Clight.eval_Etempvar.
        rewrite PTree.gso.
        -- exact Hto.
        -- exact Hto_temporary.
      * apply Clight.eval_Econst_int.
      * apply unicode_pointer_add_index.
    + apply Clight.eval_Etempvar. apply PTree.gss.
    + exact Hcast.
    + eapply Clight.assign_loc_value.
      * exact Hdestination_mode.
      * exact Hstore.
Qed.

Definition unicode_copy_four_indexed_body
    (to_identifier from_identifier
      temporary0 temporary1 temporary2 temporary3 : ident)
    (source_index0 source_index1 source_index2 source_index3
      destination_index0 destination_index1
      destination_index2 destination_index3 : Integers.Int.int)
    (source_type destination_type : type) : Clight.statement :=
  Clight.Ssequence
    (unicode_copy_indexed_cell_body
      to_identifier from_identifier temporary0
      source_index0 destination_index0 source_type destination_type)
    (Clight.Ssequence
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary1
        source_index1 destination_index1 source_type destination_type)
      (Clight.Ssequence
        (unicode_copy_indexed_cell_body
          to_identifier from_identifier temporary2
          source_index2 destination_index2 source_type destination_type)
        (unicode_copy_indexed_cell_body
          to_identifier from_identifier temporary3
          source_index3 destination_index3
          source_type destination_type))).

Theorem unicode_copy_four_indexed_executes_from_cells :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment0 temporary_environment1
      temporary_environment2 temporary_environment3
      temporary_environment4 : Clight.temp_env)
    (memory0 memory1 memory2 memory3 memory4 : Memory.Mem.mem)
    (to_identifier from_identifier
      temporary0 temporary1 temporary2 temporary3 : ident)
    (source_index0 source_index1 source_index2 source_index3
      destination_index0 destination_index1
      destination_index2 destination_index3 : Integers.Int.int)
    (source_type destination_type : type),
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary0
        source_index0 destination_index0 source_type destination_type)
      Events.E0 temporary_environment1 memory1
      ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment1 memory1
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary1
        source_index1 destination_index1 source_type destination_type)
      Events.E0 temporary_environment2 memory2
      ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment2 memory2
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary2
        source_index2 destination_index2 source_type destination_type)
      Events.E0 temporary_environment3 memory3
      ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment3 memory3
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary3
        source_index3 destination_index3 source_type destination_type)
      Events.E0 temporary_environment4 memory4
      ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0
      (unicode_copy_four_indexed_body
        to_identifier from_identifier
        temporary0 temporary1 temporary2 temporary3
        source_index0 source_index1 source_index2 source_index3
        destination_index0 destination_index1
        destination_index2 destination_index3
        source_type destination_type)
      Events.E0 temporary_environment4 memory4
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment.
  intros temporary_environment0 temporary_environment1.
  intros temporary_environment2 temporary_environment3.
  intros temporary_environment4 memory0 memory1 memory2 memory3 memory4.
  intros to_identifier from_identifier.
  intros temporary0 temporary1 temporary2 temporary3.
  intros source_index0 source_index1 source_index2 source_index3.
  intros destination_index0 destination_index1.
  intros destination_index2 destination_index3.
  intros source_type destination_type Hcell0 Hcell1 Hcell2 Hcell3.
  unfold unicode_copy_four_indexed_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment1) (m1 := memory1).
  - exact Hcell0.
  - eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0)
           (le1 := temporary_environment2) (m1 := memory2).
    + exact Hcell1.
    + eapply ClightBigstep.exec_Sseq_1
        with (t1 := Events.E0) (t2 := Events.E0)
             (le1 := temporary_environment3) (m1 := memory3).
      * exact Hcell2.
      * exact Hcell3.
Qed.

(** Inside the unrolled [while], Clight associates the fourth assignment
    with the two following pointer increments.  This is semantically the same
    four-cell kernel, but its exact statement tree differs from the standalone
    four-cell helper, so we retain the emitted association explicitly. *)
Definition unicode_copy_four_then_two_sets_body
    (to_identifier from_identifier
      temporary0 temporary1 temporary2 temporary3 : ident)
    (source_index0 source_index1 source_index2 source_index3
      destination_index0 destination_index1
      destination_index2 destination_index3 : Integers.Int.int)
    (source_type destination_type : type)
    (first_set second_set : Clight.statement) : Clight.statement :=
  Clight.Ssequence
    (unicode_copy_indexed_cell_body
      to_identifier from_identifier temporary0
      source_index0 destination_index0 source_type destination_type)
    (Clight.Ssequence
      (unicode_copy_indexed_cell_body
        to_identifier from_identifier temporary1
        source_index1 destination_index1 source_type destination_type)
      (Clight.Ssequence
        (unicode_copy_indexed_cell_body
          to_identifier from_identifier temporary2
          source_index2 destination_index2 source_type destination_type)
        (Clight.Ssequence
          (unicode_copy_indexed_cell_body
            to_identifier from_identifier temporary3
            source_index3 destination_index3 source_type destination_type)
          (Clight.Ssequence first_set second_set)))).

Theorem unicode_copy_four_then_two_sets_executes :
  forall function_entry ge environment
    temporary_environment0 temporary_environment1
    temporary_environment2 temporary_environment3
    temporary_environment4 temporary_environment5
    temporary_environment6
    memory0 memory1 memory2 memory3 memory4
    to_identifier from_identifier
    temporary0 temporary1 temporary2 temporary3
    source_index0 source_index1 source_index2 source_index3
    destination_index0 destination_index1
    destination_index2 destination_index3
    source_type destination_type first_set second_set,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0
      (unicode_copy_indexed_cell_body to_identifier from_identifier
        temporary0 source_index0 destination_index0
        source_type destination_type)
      Events.E0 temporary_environment1 memory1 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment1 memory1
      (unicode_copy_indexed_cell_body to_identifier from_identifier
        temporary1 source_index1 destination_index1
        source_type destination_type)
      Events.E0 temporary_environment2 memory2 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment2 memory2
      (unicode_copy_indexed_cell_body to_identifier from_identifier
        temporary2 source_index2 destination_index2
        source_type destination_type)
      Events.E0 temporary_environment3 memory3 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment3 memory3
      (unicode_copy_indexed_cell_body to_identifier from_identifier
        temporary3 source_index3 destination_index3
        source_type destination_type)
      Events.E0 temporary_environment4 memory4 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment4 memory4 first_set Events.E0
      temporary_environment5 memory4 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment5 memory4 second_set Events.E0
      temporary_environment6 memory4 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0
      (unicode_copy_four_then_two_sets_body to_identifier from_identifier
        temporary0 temporary1 temporary2 temporary3
        source_index0 source_index1 source_index2 source_index3
        destination_index0 destination_index1 destination_index2
        destination_index3 source_type destination_type first_set second_set)
      Events.E0 temporary_environment6 memory4 ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment.
  intros temporary_environment0 temporary_environment1.
  intros temporary_environment2 temporary_environment3.
  intros temporary_environment4 temporary_environment5.
  intros temporary_environment6 memory0 memory1 memory2 memory3 memory4.
  intros to_identifier from_identifier.
  intros temporary0 temporary1 temporary2 temporary3.
  intros source_index0 source_index1 source_index2 source_index3.
  intros destination_index0 destination_index1.
  intros destination_index2 destination_index3.
  intros source_type destination_type first_set second_set.
  intros Hcell0 Hcell1 Hcell2 Hcell3 Hfirst Hsecond.
  unfold unicode_copy_four_then_two_sets_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hcell0 |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hcell1 |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hcell2 |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hcell3 |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hfirst |].
  exact Hsecond.
Qed.

(** Object-backed Unicode buffers are resolved by the three concrete
    [_PyUnicode_DATA] storage cases.  These definitions keep that branch
    structure in Clight and expose only actual expression evaluation and
    memory-load premises.  In particular, no premise assumes that the whole
    copy statement already executes. *)
Inductive unicode_data_route : Type :=
  | UnicodeCompactASCII
  | UnicodeCompactNonASCII
  | UnicodeLegacyData.

Definition unicode_state_bitfield_expression
    (ascii_identifier ascii_structure state_identifier state_structure
      bit_identifier : ident) : Clight.expr :=
  Clight.Efield
    (Clight.Efield
      (Clight.Ederef
        (Clight.Etempvar ascii_identifier
          (Tpointer (Tstruct ascii_structure noattr) noattr))
        (Tstruct ascii_structure noattr))
      state_identifier (Tstruct state_structure noattr))
    bit_identifier tint.

Definition unicode_nested_field_offset
    (base_offset : Integers.ptrofs) (outer_offset inner_offset : Z) :
    Integers.ptrofs :=
  Integers.Ptrofs.add
    (Integers.Ptrofs.add base_offset
      (Integers.Ptrofs.repr outer_offset))
    (Integers.Ptrofs.repr inner_offset).

Theorem unicode_state_bitfield_eval_from_load :
  forall (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env) (memory : Memory.Mem.mem)
    ascii_identifier ascii_structure state_identifier state_structure
    bit_identifier ascii_composite state_composite
    object_block object_offset state_word state_delta bit_delta
    bit_position bit_width,
    temporary_environment ! ascii_identifier =
      Some (Values.Vptr object_block object_offset) ->
    (Clight.genv_cenv ge) ! ascii_structure = Some ascii_composite ->
    Ctypes.field_offset (Clight.genv_cenv ge) state_identifier
      (Ctypes.co_members ascii_composite) =
      Errors.OK (state_delta, Ctypes.Full) ->
    (Clight.genv_cenv ge) ! state_structure = Some state_composite ->
    Ctypes.field_offset (Clight.genv_cenv ge) bit_identifier
      (Ctypes.co_members state_composite) =
      Errors.OK
        (bit_delta,
          Ctypes.Bits Ctypes.I32 Ctypes.Unsigned
            bit_position bit_width) ->
    (0 <= bit_position)%Z ->
    (0 < bit_width <= Ctypes.bitsize_intsize Ctypes.I32)%Z ->
    (bit_position + bit_width <=
      Cop.bitsize_carrier Ctypes.I32)%Z ->
    Ctypes.Signed =
      (if Coqlib.zlt bit_width
        (Ctypes.bitsize_intsize Ctypes.I32)
       then Ctypes.Signed else Ctypes.Unsigned) ->
    Memory.Mem.load AST.Mint32 memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset
          object_offset state_delta bit_delta)) =
      Some (Values.Vint state_word) ->
    Clight.eval_expr ge environment temporary_environment memory
      (unicode_state_bitfield_expression
        ascii_identifier ascii_structure state_identifier
        state_structure bit_identifier)
      (Values.Vint
        (Cop.bitfield_extract Ctypes.I32 Ctypes.Unsigned
          bit_position bit_width state_word)).
Proof.
  intros ge environment temporary_environment memory.
  intros ascii_identifier ascii_structure state_identifier.
  intros state_structure bit_identifier ascii_composite state_composite.
  intros object_block object_offset state_word state_delta bit_delta.
  intros bit_position bit_width Hbound Hascii Hstate_offset.
  intros Hstate Hbit_offset Hposition Hwidth Hcarrier Hsign Hload.
  unfold unicode_state_bitfield_expression.
  eapply Clight.eval_Elvalue.
  - eapply Clight.eval_Efield_struct.
    + eapply Clight.eval_Elvalue.
      * eapply Clight.eval_Efield_struct.
        -- eapply Clight.eval_Elvalue.
           ++ apply Clight.eval_Ederef.
              apply Clight.eval_Etempvar.
              exact Hbound.
           ++ apply Clight.deref_loc_copy.
              reflexivity.
        -- reflexivity.
        -- exact Hascii.
        -- exact Hstate_offset.
      * apply Clight.deref_loc_copy.
        reflexivity.
    + reflexivity.
    + exact Hstate.
    + exact Hbit_offset.
  - apply Clight.deref_loc_bitfield.
    eapply Cop.load_bitfield_intro.
    + exact Hposition.
    + exact Hwidth.
    + exact Hcarrier.
    + exact Hsign.
    + exact Hload.
Qed.

Definition unicode_pointer_after_struct_from_typed_temp_expression
    (identifier structure_identifier : ident) : Clight.expr :=
  Clight.Ecast
    (Clight.Ebinop Cop.Oadd
      (Clight.Etempvar identifier
        (Tpointer (Tstruct structure_identifier noattr) noattr))
      (Clight.Econst_int Integers.Int.one tint)
      (Tpointer (Tstruct structure_identifier noattr) noattr))
    (Tpointer tvoid noattr).

Theorem unicode_pointer_after_struct_from_typed_temp_eval :
  forall ge environment temporary_environment memory
    identifier structure_identifier object_block object_offset,
    temporary_environment ! identifier =
      Some (Values.Vptr object_block object_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (unicode_pointer_after_struct_from_typed_temp_expression
        identifier structure_identifier)
      (Values.Vptr object_block
        (unicode_indexed_offset ge
          (Tstruct structure_identifier noattr)
          object_offset Integers.Int.one)).
Proof.
  intros ge environment temporary_environment memory.
  intros identifier structure_identifier object_block object_offset Hbound.
  unfold unicode_pointer_after_struct_from_typed_temp_expression.
  eapply Clight.eval_Ecast.
  - eapply Clight.eval_Ebinop.
    + apply Clight.eval_Etempvar. exact Hbound.
    + apply Clight.eval_Econst_int.
    + apply unicode_pointer_add_index.
  - reflexivity.
Qed.

Definition unicode_pointer_after_struct_from_cast_temp_expression
    (identifier source_structure target_structure : ident) : Clight.expr :=
  Clight.Ecast
    (Clight.Ebinop Cop.Oadd
      (Clight.Ecast
        (Clight.Etempvar identifier
          (Tpointer (Tstruct source_structure noattr) noattr))
        (Tpointer (Tstruct target_structure noattr) noattr))
      (Clight.Econst_int Integers.Int.one tint)
      (Tpointer (Tstruct target_structure noattr) noattr))
    (Tpointer tvoid noattr).

Theorem unicode_pointer_after_struct_from_cast_temp_eval :
  forall ge environment temporary_environment memory
    identifier source_structure target_structure object_block object_offset,
    temporary_environment ! identifier =
      Some (Values.Vptr object_block object_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (unicode_pointer_after_struct_from_cast_temp_expression
        identifier source_structure target_structure)
      (Values.Vptr object_block
        (unicode_indexed_offset ge
          (Tstruct target_structure noattr)
          object_offset Integers.Int.one)).
Proof.
  intros ge environment temporary_environment memory.
  intros identifier source_structure target_structure.
  intros object_block object_offset Hbound.
  unfold unicode_pointer_after_struct_from_cast_temp_expression.
  eapply Clight.eval_Ecast.
  - eapply Clight.eval_Ebinop.
    + eapply Clight.eval_Ecast.
      * apply Clight.eval_Etempvar. exact Hbound.
      * reflexivity.
    + apply Clight.eval_Econst_int.
    + apply unicode_pointer_add_index.
  - reflexivity.
Qed.

Definition unicode_data_pointer_field_expression
    (object_identifier object_structure unicode_structure
      data_identifier data_union any_identifier : ident) : Clight.expr :=
  Clight.Efield
    (Clight.Efield
      (Clight.Ederef
        (Clight.Ecast
          (Clight.Etempvar object_identifier
            (Tpointer (Tstruct object_structure noattr) noattr))
          (Tpointer (Tstruct unicode_structure noattr) noattr))
        (Tstruct unicode_structure noattr))
      data_identifier (Tunion data_union noattr))
    any_identifier (Tpointer tvoid noattr).

Theorem unicode_data_pointer_field_eval_from_load :
  forall (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env) (memory : Memory.Mem.mem)
    object_identifier object_structure unicode_structure
    data_identifier data_union any_identifier
    unicode_composite data_composite pointer_chunk
    object_block object_offset data_block data_offset
    data_delta any_delta,
    temporary_environment ! object_identifier =
      Some (Values.Vptr object_block object_offset) ->
    (Clight.genv_cenv ge) ! unicode_structure = Some unicode_composite ->
    Ctypes.field_offset (Clight.genv_cenv ge) data_identifier
      (Ctypes.co_members unicode_composite) =
      Errors.OK (data_delta, Ctypes.Full) ->
    (Clight.genv_cenv ge) ! data_union = Some data_composite ->
    Ctypes.union_field_offset (Clight.genv_cenv ge) any_identifier
      (Ctypes.co_members data_composite) =
      Errors.OK (any_delta, Ctypes.Full) ->
    Ctypes.access_mode (Tpointer tvoid noattr) =
      Ctypes.By_value pointer_chunk ->
    Memory.Mem.load pointer_chunk memory object_block
      (Integers.Ptrofs.unsigned
        (unicode_nested_field_offset
          object_offset data_delta any_delta)) =
      Some (Values.Vptr data_block data_offset) ->
    Clight.eval_expr ge environment temporary_environment memory
      (unicode_data_pointer_field_expression
        object_identifier object_structure unicode_structure
        data_identifier data_union any_identifier)
      (Values.Vptr data_block data_offset).
Proof.
  intros ge environment temporary_environment memory.
  intros object_identifier object_structure unicode_structure.
  intros data_identifier data_union any_identifier.
  intros unicode_composite data_composite pointer_chunk.
  intros object_block object_offset data_block data_offset.
  intros data_delta any_delta Hbound Hunicode Hdata_offset.
  intros Hdata Hany_offset Hpointer_mode Hload.
  unfold unicode_data_pointer_field_expression.
  eapply Clight.eval_Elvalue.
  - eapply Clight.eval_Efield_union.
    + eapply Clight.eval_Elvalue.
      * eapply Clight.eval_Efield_struct.
        -- eapply Clight.eval_Elvalue.
           ++ apply Clight.eval_Ederef.
              eapply Clight.eval_Ecast.
              ** apply Clight.eval_Etempvar. exact Hbound.
              ** reflexivity.
           ++ apply Clight.deref_loc_copy. reflexivity.
        -- reflexivity.
        -- exact Hunicode.
        -- exact Hdata_offset.
      * apply Clight.deref_loc_copy. reflexivity.
    + reflexivity.
    + exact Hdata.
    + exact Hany_offset.
  - eapply Clight.deref_loc_value.
    + exact Hpointer_mode.
    + exact Hload.
Qed.

Definition unicode_data_route_body
    (compact_identifier ascii_identifier data_identifier : ident)
    (compact_expression ascii_expression compact_ascii_expression
      compact_non_ascii_expression legacy_expression : Clight.expr) :
    Clight.statement :=
  Clight.Ssequence
    (Clight.Sset compact_identifier compact_expression)
    (Clight.Sifthenelse
      (Clight.Etempvar compact_identifier tint)
      (Clight.Ssequence
        (Clight.Sset ascii_identifier ascii_expression)
        (Clight.Sifthenelse
          (Clight.Etempvar ascii_identifier tint)
          (Clight.Sset data_identifier compact_ascii_expression)
          (Clight.Sset data_identifier compact_non_ascii_expression)))
      (Clight.Sset data_identifier legacy_expression)).

Definition unicode_data_route_final_temps
    (route : unicode_data_route)
    (compact_identifier ascii_identifier data_identifier : ident)
    (data_pointer : Values.val)
    (temporary_environment : Clight.temp_env) : Clight.temp_env :=
  match route with
  | UnicodeCompactASCII =>
      PTree.set data_identifier data_pointer
        (PTree.set ascii_identifier (Values.Vint Integers.Int.one)
          (PTree.set compact_identifier (Values.Vint Integers.Int.one)
            temporary_environment))
  | UnicodeCompactNonASCII =>
      PTree.set data_identifier data_pointer
        (PTree.set ascii_identifier (Values.Vint Integers.Int.zero)
          (PTree.set compact_identifier (Values.Vint Integers.Int.one)
            temporary_environment))
  | UnicodeLegacyData =>
      PTree.set data_identifier data_pointer
        (PTree.set compact_identifier (Values.Vint Integers.Int.zero)
          temporary_environment)
  end.

Definition unicode_data_route_evaluation_precondition
    (route : unicode_data_route)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env) (memory : Memory.Mem.mem)
    (compact_identifier ascii_identifier data_identifier : ident)
    (compact_expression ascii_expression compact_ascii_expression
      compact_non_ascii_expression legacy_expression : Clight.expr)
    (data_pointer : Values.val) : Prop :=
  Clight.eval_expr ge environment temporary_environment memory
    compact_expression
    (Values.Vint
      (match route with
       | UnicodeLegacyData => Integers.Int.zero
       | _ => Integers.Int.one
       end)) /\
  match route with
  | UnicodeCompactASCII =>
      Clight.eval_expr ge environment
        (PTree.set compact_identifier (Values.Vint Integers.Int.one)
          temporary_environment) memory
        ascii_expression (Values.Vint Integers.Int.one) /\
      Clight.eval_expr ge environment
        (PTree.set ascii_identifier (Values.Vint Integers.Int.one)
          (PTree.set compact_identifier (Values.Vint Integers.Int.one)
            temporary_environment)) memory
        compact_ascii_expression data_pointer
  | UnicodeCompactNonASCII =>
      Clight.eval_expr ge environment
        (PTree.set compact_identifier (Values.Vint Integers.Int.one)
          temporary_environment) memory
        ascii_expression (Values.Vint Integers.Int.zero) /\
      Clight.eval_expr ge environment
        (PTree.set ascii_identifier (Values.Vint Integers.Int.zero)
          (PTree.set compact_identifier (Values.Vint Integers.Int.one)
            temporary_environment)) memory
        compact_non_ascii_expression data_pointer
  | UnicodeLegacyData =>
      Clight.eval_expr ge environment
        (PTree.set compact_identifier (Values.Vint Integers.Int.zero)
          temporary_environment) memory
        legacy_expression data_pointer
  end.

Theorem unicode_data_route_body_executes :
  forall function_entry ge environment temporary_environment memory
    route compact_identifier ascii_identifier data_identifier
    compact_expression ascii_expression compact_ascii_expression
    compact_non_ascii_expression legacy_expression data_pointer,
    unicode_data_route_evaluation_precondition route ge environment
      temporary_environment memory compact_identifier ascii_identifier
      data_identifier compact_expression ascii_expression
      compact_ascii_expression compact_non_ascii_expression
      legacy_expression data_pointer ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (unicode_data_route_body compact_identifier ascii_identifier
        data_identifier compact_expression ascii_expression
        compact_ascii_expression compact_non_ascii_expression
        legacy_expression)
      Events.E0
      (unicode_data_route_final_temps route compact_identifier
        ascii_identifier data_identifier data_pointer
        temporary_environment)
      memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros route compact_identifier ascii_identifier data_identifier.
  intros compact_expression ascii_expression compact_ascii_expression.
  intros compact_non_ascii_expression legacy_expression data_pointer Hpre.
  destruct route; simpl in Hpre |- *; destruct Hpre as [Hcompact Hroute].
  - destruct Hroute as [Hascii Hdata].
    eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset. exact Hcompact.
    + eapply ClightBigstep.exec_Sifthenelse
        with (v1 := Values.Vint Integers.Int.one) (b := true).
      * apply Clight.eval_Etempvar. apply PTree.gss.
      * reflexivity.
      * eapply ClightBigstep.exec_Sseq_1
          with (t1 := Events.E0) (t2 := Events.E0).
        -- apply ClightBigstep.exec_Sset. exact Hascii.
        -- eapply ClightBigstep.exec_Sifthenelse
             with (v1 := Values.Vint Integers.Int.one) (b := true).
           ++ apply Clight.eval_Etempvar. apply PTree.gss.
           ++ reflexivity.
           ++ apply ClightBigstep.exec_Sset. exact Hdata.
  - destruct Hroute as [Hascii Hdata].
    eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset. exact Hcompact.
    + eapply ClightBigstep.exec_Sifthenelse
        with (v1 := Values.Vint Integers.Int.one) (b := true).
      * apply Clight.eval_Etempvar. apply PTree.gss.
      * reflexivity.
      * eapply ClightBigstep.exec_Sseq_1
          with (t1 := Events.E0) (t2 := Events.E0).
        -- apply ClightBigstep.exec_Sset. exact Hascii.
        -- eapply ClightBigstep.exec_Sifthenelse
             with (v1 := Values.Vint Integers.Int.zero) (b := false).
           ++ apply Clight.eval_Etempvar. apply PTree.gss.
           ++ reflexivity.
           ++ apply ClightBigstep.exec_Sset. exact Hdata.
  - eapply ClightBigstep.exec_Sseq_1
      with (t1 := Events.E0) (t2 := Events.E0).
    + apply ClightBigstep.exec_Sset. exact Hcompact.
    + eapply ClightBigstep.exec_Sifthenelse
        with (v1 := Values.Vint Integers.Int.zero) (b := false).
      * apply Clight.eval_Etempvar. apply PTree.gss.
      * reflexivity.
      * apply ClightBigstep.exec_Sset. exact Hroute.
Qed.

Definition unicode_object_data_copy_body
    (to_alias from_alias to_route from_route
      to_typed from_typed copy : Clight.statement) : Clight.statement :=
  Clight.Ssequence to_alias
    (Clight.Ssequence from_alias
      (Clight.Ssequence to_route
        (Clight.Ssequence from_route
          (Clight.Ssequence to_typed
            (Clight.Ssequence from_typed copy))))).

Theorem unicode_object_data_copy_body_executes :
  forall function_entry ge environment
    temporary_environment0 temporary_environment1
    temporary_environment2 temporary_environment3
    temporary_environment4 temporary_environment5
    temporary_environment6 final_temporary_environment
    initial_memory final_memory
    to_alias from_alias to_route from_route to_typed from_typed copy,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 initial_memory to_alias Events.E0
      temporary_environment1 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment1 initial_memory from_alias Events.E0
      temporary_environment2 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment2 initial_memory to_route Events.E0
      temporary_environment3 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment3 initial_memory from_route Events.E0
      temporary_environment4 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment4 initial_memory to_typed Events.E0
      temporary_environment5 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment5 initial_memory from_typed Events.E0
      temporary_environment6 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment6 initial_memory copy Events.E0
      final_temporary_environment final_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 initial_memory
      (unicode_object_data_copy_body to_alias from_alias to_route
        from_route to_typed from_typed copy)
      Events.E0 final_temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment.
  intros temporary_environment0 temporary_environment1.
  intros temporary_environment2 temporary_environment3.
  intros temporary_environment4 temporary_environment5.
  intros temporary_environment6 final_temporary_environment.
  intros initial_memory final_memory.
  intros to_alias from_alias to_route from_route to_typed from_typed copy.
  intros Hto_alias Hfrom_alias Hto_route Hfrom_route.
  intros Hto_typed Hfrom_typed Hcopy.
  unfold unicode_object_data_copy_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment1) (m1 := initial_memory);
    [exact Hto_alias |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment2) (m1 := initial_memory);
    [exact Hfrom_alias |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment3) (m1 := initial_memory);
    [exact Hto_route |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment4) (m1 := initial_memory);
    [exact Hfrom_route |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment5) (m1 := initial_memory);
    [exact Hto_typed |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0)
         (le1 := temporary_environment6) (m1 := initial_memory);
    [exact Hfrom_typed |].
  exact Hcopy.
Qed.

(** The same-kind branch reads a bit-field into a temporary and then casts
    that temporary to the unsigned-long value used by the selector and by
    [memcpy]'s address arithmetic.  Keeping this two-statement shape explicit
    lets generated certificates derive it from the same state-word load used
    for the compact/ascii route, instead of assuming the assignment executes. *)
Definition unicode_kind_assignment_body
    (temporary_identifier kind_identifier : ident)
    (kind_expression : Clight.expr) : Clight.statement :=
  Clight.Ssequence
    (Clight.Sset temporary_identifier kind_expression)
    (Clight.Sset kind_identifier
      (Clight.Ecast
        (Clight.Etempvar temporary_identifier tint) tulong)).

Theorem unicode_kind_assignment_body_executes :
  forall function_entry ge environment temporary_environment memory
    temporary_identifier kind_identifier kind_expression kind_int kind_value,
    temporary_identifier <> kind_identifier ->
    Clight.eval_expr ge environment temporary_environment memory
      kind_expression (Values.Vint kind_int) ->
    Cop.sem_cast (Values.Vint kind_int) tint tulong memory =
      Some kind_value ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment memory
      (unicode_kind_assignment_body temporary_identifier kind_identifier
        kind_expression)
      Events.E0
      (PTree.set kind_identifier kind_value
        (PTree.set temporary_identifier (Values.Vint kind_int)
          temporary_environment))
      memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment memory.
  intros temporary_identifier kind_identifier kind_expression.
  intros kind_int kind_value Hdifferent Hkind Hcast.
  unfold unicode_kind_assignment_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0).
  - apply ClightBigstep.exec_Sset. exact Hkind.
  - apply ClightBigstep.exec_Sset.
    eapply Clight.eval_Ecast.
    + apply Clight.eval_Etempvar. apply PTree.gss.
    + exact Hcast.
Qed.

(** CompCert deliberately leaves ordinary external functions abstract.  This
    bridge therefore asks only for CompCert's own [external_call] judgment for
    the extracted external function.  It does not import a Python- or
    Unicode-level result contract for [memcpy], and it does not assume the
    surrounding [Scall] statement already executes. *)
Definition unicode_external_call_body
    (function_identifier : ident) (argument_types : list type)
    (result_type : type) (calling_convention : calling_convention)
    (arguments : list Clight.expr) : Clight.statement :=
  Clight.Scall None
    (Clight.Evar function_identifier
      (Tfunction argument_types result_type calling_convention))
    arguments.

Theorem unicode_external_call_body_executes :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    (function_identifier : ident) (function_block : Values.block)
    (external_function : AST.external_function)
    (argument_types : list type) (result_type : type)
    (calling_convention : calling_convention)
    (arguments : list Clight.expr) (argument_values : list Values.val)
    (trace : Events.trace) (result_value : Values.val),
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Genv.find_def ge function_block =
      Some (AST.Gfun
        (Ctypes.External external_function argument_types
          result_type calling_convention)) ->
    Clight.eval_exprlist ge environment temporary_environment initial_memory
      arguments argument_types argument_values ->
    Events.external_call external_function ge argument_values initial_memory
      trace result_value final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (unicode_external_call_body function_identifier argument_types
        result_type calling_convention arguments)
      trace temporary_environment final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment.
  intros initial_memory final_memory function_identifier function_block.
  intros external_function argument_types result_type calling_convention.
  intros arguments argument_values trace result_value.
  intros Hnot_local Hsymbol Hdefinition Harguments Hexternal.
  unfold unicode_external_call_body.
  eapply ClightBigstep.exec_Scall with
      (vf := Values.Vptr function_block Integers.Ptrofs.zero)
      (vargs := argument_values)
      (f := Ctypes.External external_function argument_types
        result_type calling_convention)
      (t := trace) (m' := final_memory) (vres := result_value).
  - reflexivity.
  - eapply Clight.eval_Elvalue.
    + apply Clight.eval_Evar_global.
      * exact Hnot_local.
      * exact Hsymbol.
    + apply Clight.deref_loc_reference. reflexivity.
  - exact Harguments.
  - rewrite Genv.find_funct_find_funct_ptr.
    rewrite Genv.find_funct_ptr_iff.
    exact Hdefinition.
  - reflexivity.
  - apply ClightBigstep.eval_funcall_external. exact Hexternal.
Qed.

(** Allocator and realloc boundaries differ from [memcpy] in one important
    respect: their returned pointer controls the success-versus-resource-error
    branch.  This companion bridge retains that result in the actual Clight
    temporary environment.  As above, the only semantic premise is CompCert's
    own [external_call] judgment; no CPython helper contract is imported. *)
Definition unicode_external_result_call_body
    (result_identifier function_identifier : ident)
    (argument_types : list type) (result_type : type)
    (calling_convention : calling_convention)
    (arguments : list Clight.expr) : Clight.statement :=
  Clight.Scall (Some result_identifier)
    (Clight.Evar function_identifier
      (Tfunction argument_types result_type calling_convention))
    arguments.

Theorem unicode_external_result_call_body_executes :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    (result_identifier function_identifier : ident)
    (function_block : Values.block)
    (external_function : AST.external_function)
    (argument_types : list type) (result_type : type)
    (calling_convention : calling_convention)
    (arguments : list Clight.expr) (argument_values : list Values.val)
    (trace : Events.trace) (result_value : Values.val),
    environment ! function_identifier = None ->
    Genv.find_symbol ge function_identifier = Some function_block ->
    Genv.find_def ge function_block =
      Some (AST.Gfun
        (Ctypes.External external_function argument_types
          result_type calling_convention)) ->
    Clight.eval_exprlist ge environment temporary_environment initial_memory
      arguments argument_types argument_values ->
    Events.external_call external_function ge argument_values initial_memory
      trace result_value final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (unicode_external_result_call_body result_identifier
        function_identifier argument_types result_type calling_convention
        arguments)
      trace (PTree.set result_identifier result_value temporary_environment)
      final_memory ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment temporary_environment.
  intros initial_memory final_memory result_identifier function_identifier.
  intros function_block external_function argument_types result_type.
  intros calling_convention arguments argument_values trace result_value.
  intros Hnot_local Hsymbol Hdefinition Harguments Hexternal.
  unfold unicode_external_result_call_body.
  eapply ClightBigstep.exec_Scall with
      (vf := Values.Vptr function_block Integers.Ptrofs.zero)
      (vargs := argument_values)
      (f := Ctypes.External external_function argument_types
        result_type calling_convention)
      (t := trace) (m' := final_memory) (vres := result_value).
  - reflexivity.
  - eapply Clight.eval_Elvalue.
    + apply Clight.eval_Evar_global.
      * exact Hnot_local.
      * exact Hsymbol.
    + apply Clight.deref_loc_reference. reflexivity.
  - exact Harguments.
  - rewrite Genv.find_funct_find_funct_ptr.
    rewrite Genv.find_funct_ptr_iff.
    exact Hdefinition.
  - reflexivity.
  - apply ClightBigstep.eval_funcall_external. exact Hexternal.
Qed.

(** The resource quotient exposes only the source-visible distinction between
    a successful allocator return and the NULL branch that immediately calls
    [PyErr_NoMemory].  It does not expose the returned address, allocator
    trace, or allocator-private final memory. *)
Inductive unicode_resource_outcome : Type :=
| UnicodeResourceSuccess
| UnicodeResourceMemoryError.

Definition unicode_resource_outcome_code
    (outcome : unicode_resource_outcome) : Integers.Int.int :=
  match outcome with
  | UnicodeResourceSuccess => Integers.Int.zero
  | UnicodeResourceMemoryError => Integers.Int.one
  end.

Lemma unicode_resource_outcome_code_is_boolean :
  forall outcome,
    unicode_resource_outcome_code outcome = Integers.Int.zero \/
    unicode_resource_outcome_code outcome = Integers.Int.one.
Proof. intros []; simpl; auto. Qed.

(** [realloc] remains an external-runtime boundary after the CPython
    object-allocation dispatch has been compiled to Clight.  The guarded
    relational proof keeps that semantics parametric and couples one
    source-bound callback vector on both sides.  A stronger prefix capability
    is defined below only for an optional whole-runtime adequacy theorem; it
    is independent of every CPython helper name and is not a refinement
    premise. *)
Definition unicode_realloc_callback_values
    (context : Values.val) (old_block : Values.block)
    (old_offset : Integers.ptrofs) (new_size : Integers.Int64.int) :
    list Values.val :=
  context :: Values.Vptr old_block old_offset ::
    Values.Vlong new_size :: nil.

(** Optional library fact: two executions of the same callback with the same
    trace have equal result and final memory by CompCert's external-call
    properties.  The generated refinement does not need this lemma: it reuses
    one exact execution witness on both sides and therefore remains parametric
    even without opening the external-call properties. *)
Lemma unicode_realloc_callback_same_trace_deterministic :
  forall external_function ge context old_block old_offset new_size
    initial_memory trace left_result left_memory right_result right_memory,
    Events.external_call external_function ge
      (unicode_realloc_callback_values context old_block old_offset new_size)
      initial_memory trace left_result left_memory ->
    Events.external_call external_function ge
      (unicode_realloc_callback_values context old_block old_offset new_size)
      initial_memory trace right_result right_memory ->
    left_result = right_result /\ left_memory = right_memory.
Proof.
  intros external_function ge context old_block old_offset new_size.
  intros initial_memory trace left_result left_memory.
  intros right_result right_memory Hleft Hright.
  eapply Events.external_call_deterministic; eauto.
Qed.

Inductive unicode_realloc_prefix_result
    (old_block : Values.block) (old_offset : Integers.ptrofs)
    (prefix_length : Z) (prefix_bytes : list memval)
    (final_memory : Memory.Mem.mem) : Values.val -> Prop :=
| UnicodeReallocPrefixNull :
    Memory.Mem.loadbytes final_memory old_block
      (Integers.Ptrofs.unsigned old_offset) prefix_length =
      Some prefix_bytes ->
    unicode_realloc_prefix_result old_block old_offset
      prefix_length prefix_bytes final_memory Values.Vnullptr
| UnicodeReallocPrefixSuccess :
    forall result_block result_offset,
      Memory.Mem.valid_pointer final_memory result_block
        (Integers.Ptrofs.unsigned result_offset) = true ->
      Memory.Mem.loadbytes final_memory result_block
        (Integers.Ptrofs.unsigned result_offset) prefix_length =
        Some prefix_bytes ->
      unicode_realloc_prefix_result old_block old_offset
        prefix_length prefix_bytes final_memory
        (Values.Vptr result_block result_offset).

Definition unicode_realloc_prefix_capability
    (external_function : AST.external_function) (ge : Senv.t) : Prop :=
  forall context old_block old_offset new_size initial_memory
    trace result final_memory prefix_length prefix_bytes,
    (0 <= prefix_length <= Integers.Int64.unsigned new_size)%Z ->
    Memory.Mem.loadbytes initial_memory old_block
      (Integers.Ptrofs.unsigned old_offset) prefix_length =
      Some prefix_bytes ->
    Events.external_call external_function ge
      (unicode_realloc_callback_values context old_block old_offset
        new_size)
      initial_memory trace result final_memory ->
    unicode_realloc_prefix_result old_block old_offset
      prefix_length prefix_bytes final_memory result.

(** This stronger, unary prefix property belongs to runtime/heap adequacy.
    It is intentionally not a premise of guarded contextual refinement: the
    latter compares the two actual C executions parametrically in the shared
    external semantics.  A verified libc or allocator model may instantiate
    this capability when a separate Python-heap adequacy theorem needs it. *)

Lemma unicode_realloc_prefix_capability_observes :
  forall external_function ge context old_block old_offset new_size
    initial_memory trace result final_memory prefix_length prefix_bytes,
    unicode_realloc_prefix_capability external_function ge ->
    (0 <= prefix_length <= Integers.Int64.unsigned new_size)%Z ->
    Memory.Mem.loadbytes initial_memory old_block
      (Integers.Ptrofs.unsigned old_offset) prefix_length =
      Some prefix_bytes ->
    Events.external_call external_function ge
      (unicode_realloc_callback_values context old_block old_offset
        new_size)
      initial_memory trace result final_memory ->
    unicode_realloc_prefix_result old_block old_offset
      prefix_length prefix_bytes final_memory result.
Proof.
  intros external_function ge context old_block old_offset new_size.
  intros initial_memory trace result final_memory prefix_length prefix_bytes.
  intros Hcapability Hbounds Hload Hcall.
  eapply Hcapability; eauto.
Qed.

Lemma unicode_realloc_prefix_result_pointer_valid :
  forall old_block old_offset prefix_length prefix_bytes final_memory
    result_block result_offset,
    unicode_realloc_prefix_result old_block old_offset prefix_length
      prefix_bytes final_memory (Values.Vptr result_block result_offset) ->
    Memory.Mem.valid_pointer final_memory result_block
      (Integers.Ptrofs.unsigned result_offset) = true.
Proof.
  intros old_block old_offset prefix_length prefix_bytes final_memory.
  intros result_block result_offset Hresult.
  inversion Hresult; subst. assumption.
Qed.

Definition unicode_allocator_callback_argument_types : list Ctypes.type :=
  Tpointer tvoid noattr :: Tpointer tvoid noattr :: tulong :: nil.

Definition unicode_allocator_callback_arguments
    (context_identifier pointer_identifier size_identifier : ident) :
    list Clight.expr :=
  Clight.Etempvar context_identifier (Tpointer tvoid noattr) ::
  Clight.Etempvar pointer_identifier (Tpointer tvoid noattr) ::
  Clight.Etempvar size_identifier tulong :: nil.

Definition unicode_allocator_result_classifier_body
    (result_identifier call_result_identifier callback_identifier
      context_identifier pointer_identifier size_identifier : ident) :
    Clight.statement :=
  Clight.Ssequence
    (Clight.Ssequence
      (unicode_external_result_call_body call_result_identifier
        callback_identifier unicode_allocator_callback_argument_types
        (Tpointer tvoid noattr) AST.cc_default
        (unicode_allocator_callback_arguments context_identifier
          pointer_identifier size_identifier))
      (Clight.Sset result_identifier
        (Clight.Etempvar call_result_identifier
          (Tpointer tvoid noattr))))
    (Clight.Ssequence
      (Clight.Sifthenelse
        (Clight.Ebinop Cop.Oeq
          (Clight.Etempvar result_identifier (Tpointer tvoid noattr))
          (Clight.Ecast
            (Clight.Econst_int Integers.Int.zero tint)
            (Tpointer tvoid noattr)) tint)
        (Clight.Sreturn
          (Some (Clight.Econst_int Integers.Int.one tint)))
        Clight.Sskip)
      (Clight.Sreturn
        (Some (Clight.Econst_int Integers.Int.zero tint)))).

Definition unicode_allocator_classifier_temps
    (result_identifier call_result_identifier : ident)
    (result_value : Values.val)
    (temporary_environment : Clight.temp_env) : Clight.temp_env :=
  PTree.set result_identifier result_value
    (PTree.set call_result_identifier result_value temporary_environment).

Theorem unicode_allocator_classifier_executes_memory_error :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    (result_identifier call_result_identifier callback_identifier
      context_identifier pointer_identifier size_identifier : ident)
    (callback_block : Values.block)
    (external_function : AST.external_function)
    (argument_values : list Values.val) (trace : Events.trace),
    environment ! callback_identifier = None ->
    Genv.find_symbol ge callback_identifier = Some callback_block ->
    Genv.find_def ge callback_block =
      Some (AST.Gfun
        (Ctypes.External external_function
          unicode_allocator_callback_argument_types
          (Tpointer tvoid noattr) AST.cc_default)) ->
    Clight.eval_exprlist ge environment temporary_environment initial_memory
      (unicode_allocator_callback_arguments context_identifier
        pointer_identifier size_identifier)
      unicode_allocator_callback_argument_types argument_values ->
    Events.external_call external_function ge argument_values initial_memory
      trace Values.Vnullptr final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (unicode_allocator_result_classifier_body result_identifier
        call_result_identifier callback_identifier context_identifier
        pointer_identifier size_identifier)
      trace
      (unicode_allocator_classifier_temps result_identifier
        call_result_identifier Values.Vnullptr temporary_environment)
      final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vint
          (unicode_resource_outcome_code UnicodeResourceMemoryError),
          tint))).
Proof.
  intros function_entry ge environment temporary_environment.
  intros initial_memory final_memory result_identifier.
  intros call_result_identifier callback_identifier context_identifier.
  intros pointer_identifier size_identifier callback_block.
  intros external_function argument_values trace.
  intros Hnot_local Hsymbol Hdefinition Harguments Hexternal.
  unfold unicode_allocator_result_classifier_body.
  unfold unicode_allocator_classifier_temps.
  replace trace with (trace ** Events.E0) at 1
    by exact (E0_right trace).
  eapply ClightBigstep.exec_Sseq_1 with
      (t1 := trace) (t2 := Events.E0).
  - replace trace with (trace ** Events.E0) at 1
      by exact (E0_right trace).
    eapply ClightBigstep.exec_Sseq_1 with
        (t1 := trace) (t2 := Events.E0).
    + eapply unicode_external_result_call_body_executes; eauto.
    + apply ClightBigstep.exec_Sset.
      apply Clight.eval_Etempvar. rewrite PTree.gss. reflexivity.
  - eapply ClightBigstep.exec_Sseq_2.
    + eapply ClightBigstep.exec_Sifthenelse
          with (v1 := Values.Vint Integers.Int.one) (b := true).
      * eapply Clight.eval_Ebinop.
        -- apply Clight.eval_Etempvar. rewrite PTree.gss. reflexivity.
        -- eapply Clight.eval_Ecast.
           ++ apply Clight.eval_Econst_int.
           ++ reflexivity.
        -- reflexivity.
      * reflexivity.
      * apply ClightBigstep.exec_Sreturn_some.
        apply Clight.eval_Econst_int.
    + discriminate.
Qed.

Theorem unicode_allocator_classifier_executes_success :
  forall
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (temporary_environment : Clight.temp_env)
    (initial_memory final_memory : Memory.Mem.mem)
    (result_identifier call_result_identifier callback_identifier
      context_identifier pointer_identifier size_identifier : ident)
    (callback_block result_block : Values.block)
    (result_offset : Integers.Ptrofs.int)
    (external_function : AST.external_function)
    (argument_values : list Values.val) (trace : Events.trace),
    environment ! callback_identifier = None ->
    Genv.find_symbol ge callback_identifier = Some callback_block ->
    Genv.find_def ge callback_block =
      Some (AST.Gfun
        (Ctypes.External external_function
          unicode_allocator_callback_argument_types
          (Tpointer tvoid noattr) AST.cc_default)) ->
    Clight.eval_exprlist ge environment temporary_environment initial_memory
      (unicode_allocator_callback_arguments context_identifier
        pointer_identifier size_identifier)
      unicode_allocator_callback_argument_types argument_values ->
    Events.external_call external_function ge argument_values initial_memory
      trace (Values.Vptr result_block result_offset) final_memory ->
    Memory.Mem.valid_pointer final_memory result_block
      (Integers.Ptrofs.unsigned result_offset) = true ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment initial_memory
      (unicode_allocator_result_classifier_body result_identifier
        call_result_identifier callback_identifier context_identifier
        pointer_identifier size_identifier)
      trace
      (unicode_allocator_classifier_temps result_identifier
        call_result_identifier (Values.Vptr result_block result_offset)
        temporary_environment)
      final_memory
      (ClightBigstep.Out_return
        (Some (Values.Vint
          (unicode_resource_outcome_code UnicodeResourceSuccess),
          tint))).
Proof.
  intros function_entry ge environment temporary_environment.
  intros initial_memory final_memory result_identifier.
  intros call_result_identifier callback_identifier context_identifier.
  intros pointer_identifier size_identifier callback_block result_block.
  intros result_offset external_function argument_values trace.
  intros Hnot_local Hsymbol Hdefinition Harguments Hexternal Hvalid.
  unfold unicode_allocator_result_classifier_body.
  unfold unicode_allocator_classifier_temps.
  replace trace with (trace ** Events.E0) at 1
    by exact (E0_right trace).
  eapply ClightBigstep.exec_Sseq_1 with
      (t1 := trace) (t2 := Events.E0).
  - replace trace with (trace ** Events.E0) at 1
      by exact (E0_right trace).
    eapply ClightBigstep.exec_Sseq_1 with
        (t1 := trace) (t2 := Events.E0).
    + eapply unicode_external_result_call_body_executes; eauto.
    + apply ClightBigstep.exec_Sset.
      apply Clight.eval_Etempvar. rewrite PTree.gss. reflexivity.
  - eapply ClightBigstep.exec_Sseq_1 with
        (t1 := Events.E0) (t2 := Events.E0).
    + eapply ClightBigstep.exec_Sifthenelse
          with (v1 := Values.Vint Integers.Int.zero) (b := false).
      * eapply Clight.eval_Ebinop.
        -- apply Clight.eval_Etempvar. rewrite PTree.gss. reflexivity.
        -- eapply Clight.eval_Ecast.
           ++ apply Clight.eval_Econst_int.
           ++ reflexivity.
        -- simpl. unfold Cop.sem_cmp, Cop.cmp_ptr.
           simpl. rewrite Hvalid. reflexivity.
      * reflexivity.
      * apply ClightBigstep.exec_Sskip.
    + apply ClightBigstep.exec_Sreturn_some.
      apply Clight.eval_Econst_int.
Qed.

Definition unicode_same_kind_object_copy_body
    (from_alias to_alias from_kind to_kind from_route to_route
      selected_call : Clight.statement)
    (selector_expression : Clight.expr) : Clight.statement :=
  Clight.Ssequence from_alias
    (Clight.Ssequence to_alias
      (Clight.Ssequence from_kind
        (Clight.Ssequence to_kind
          (Clight.Ssequence from_route
            (Clight.Ssequence to_route
              (Clight.Sifthenelse selector_expression
                selected_call Clight.Sskip)))))).

Theorem unicode_same_kind_object_copy_body_executes_selected :
  forall function_entry ge environment
    temporary_environment0 temporary_environment1
    temporary_environment2 temporary_environment3
    temporary_environment4 temporary_environment5
    temporary_environment6 final_temporary_environment
    initial_memory final_memory
    from_alias to_alias from_kind to_kind from_route to_route
    selected_call selector_expression selector_value trace,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 initial_memory from_alias Events.E0
      temporary_environment1 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment1 initial_memory to_alias Events.E0
      temporary_environment2 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment2 initial_memory from_kind Events.E0
      temporary_environment3 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment3 initial_memory to_kind Events.E0
      temporary_environment4 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment4 initial_memory from_route Events.E0
      temporary_environment5 initial_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment5 initial_memory to_route Events.E0
      temporary_environment6 initial_memory ClightBigstep.Out_normal ->
    Clight.eval_expr ge environment temporary_environment6 initial_memory
      selector_expression selector_value ->
    Cop.bool_val selector_value (Clight.typeof selector_expression)
      initial_memory = Some true ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment6 initial_memory selected_call trace
      final_temporary_environment final_memory ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 initial_memory
      (unicode_same_kind_object_copy_body from_alias to_alias from_kind
        to_kind from_route to_route selected_call selector_expression)
      trace final_temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment.
  intros temporary_environment0 temporary_environment1.
  intros temporary_environment2 temporary_environment3.
  intros temporary_environment4 temporary_environment5.
  intros temporary_environment6 final_temporary_environment.
  intros initial_memory final_memory.
  intros from_alias to_alias from_kind to_kind from_route to_route.
  intros selected_call selector_expression selector_value trace.
  intros Hfrom_alias Hto_alias Hfrom_kind Hto_kind Hfrom_route Hto_route.
  intros Hselector Hselector_true Hcall.
  unfold unicode_same_kind_object_copy_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := trace);
    [exact Hfrom_alias |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := trace);
    [exact Hto_alias |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := trace);
    [exact Hfrom_kind |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := trace);
    [exact Hto_kind |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := trace);
    [exact Hfrom_route |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := trace);
    [exact Hto_route |].
  eapply ClightBigstep.exec_Sifthenelse
    with (v1 := selector_value) (b := true).
  - exact Hselector.
  - exact Hselector_true.
  - exact Hcall.
Qed.

(** A finite Clight [while] execution is reconstructed from its condition
    evaluations and one concrete body execution per iteration.  Generated
    Unicode certificates do not expose this relation directly as a premise:
    they build it from per-iteration [Mem.load]/[Mem.store] traces below. *)
Inductive unicode_while_execution_trace
    (function_entry :
      Clight.genv -> Clight.function -> list Values.val ->
      Memory.Mem.mem -> Clight.env -> Clight.temp_env ->
      Memory.Mem.mem -> Prop)
    (ge : Clight.genv) (environment : Clight.env)
    (condition : Clight.expr) (body : Clight.statement) :
    Clight.temp_env -> Memory.Mem.mem ->
    Clight.temp_env -> Memory.Mem.mem -> Prop :=
  | UnicodeWhileTraceStop :
      forall temporary_environment memory condition_value,
        Clight.eval_expr ge environment temporary_environment memory
          condition condition_value ->
        Cop.bool_val condition_value (Clight.typeof condition) memory =
          Some false ->
        unicode_while_execution_trace function_entry ge environment
          condition body temporary_environment memory
          temporary_environment memory
  | UnicodeWhileTraceStep :
      forall temporary_environment0 memory0 condition_value
        temporary_environment1 memory1
        final_temporary_environment final_memory,
        Clight.eval_expr ge environment temporary_environment0 memory0
          condition condition_value ->
        Cop.bool_val condition_value (Clight.typeof condition) memory0 =
          Some true ->
        ClightBigstep.exec_stmt function_entry ge environment
          temporary_environment0 memory0 body Events.E0
          temporary_environment1 memory1 ClightBigstep.Out_normal ->
        unicode_while_execution_trace function_entry ge environment
          condition body temporary_environment1 memory1
          final_temporary_environment final_memory ->
        unicode_while_execution_trace function_entry ge environment
          condition body temporary_environment0 memory0
          final_temporary_environment final_memory.

Theorem unicode_while_executes_from_trace :
  forall function_entry ge environment condition body
    temporary_environment0 memory0
    final_temporary_environment final_memory,
    unicode_while_execution_trace function_entry ge environment
      condition body temporary_environment0 memory0
      final_temporary_environment final_memory ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0 (Clight.Swhile condition body)
      Events.E0 final_temporary_environment final_memory
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment condition body.
  intros temporary_environment0 memory0.
  intros final_temporary_environment final_memory Htrace.
  induction Htrace.
  - unfold Clight.Swhile.
    eapply ClightBigstep.exec_Sloop_stop1.
    + eapply ClightBigstep.exec_Sseq_2.
      * eapply ClightBigstep.exec_Sifthenelse
          with (v1 := condition_value) (b := false).
        -- exact H.
        -- exact H0.
        -- apply ClightBigstep.exec_Sbreak.
      * discriminate.
    + apply ClightBigstep.Out_break_or_return_B.
  - unfold Clight.Swhile in *.
    eapply ClightBigstep.exec_Sloop_loop
      with (t1 := Events.E0) (t2 := Events.E0) (t3 := Events.E0)
           (le1 := temporary_environment1) (m1 := memory1)
           (le2 := temporary_environment1) (m2 := memory1)
           (out1 := ClightBigstep.Out_normal).
    + eapply ClightBigstep.exec_Sseq_1
        with (t1 := Events.E0) (t2 := Events.E0).
      * eapply ClightBigstep.exec_Sifthenelse
          with (v1 := condition_value) (b := true).
        -- exact H.
        -- exact H0.
        -- apply ClightBigstep.exec_Sskip.
      * exact H1.
    + apply ClightBigstep.Out_normal_or_continue_N.
    + apply ClightBigstep.exec_Sskip.
    + exact IHHtrace.
Qed.

Definition unicode_copy_loop_object_body
    (to_alias from_alias to_route from_route
      set_to set_iter set_end set_unrolled_count set_unrolled_end
      unrolled_loop tail_loop : Clight.statement) : Clight.statement :=
  Clight.Ssequence to_alias
    (Clight.Ssequence from_alias
      (Clight.Ssequence to_route
        (Clight.Ssequence from_route
          (Clight.Ssequence set_to
            (Clight.Ssequence set_iter
              (Clight.Ssequence set_end
                (Clight.Ssequence set_unrolled_count
                  (Clight.Ssequence set_unrolled_end
                    (Clight.Ssequence unrolled_loop tail_loop))))))))).

Theorem unicode_copy_loop_object_body_executes :
  forall function_entry ge environment
    temporary_environment0 temporary_environment1
    temporary_environment2 temporary_environment3
    temporary_environment4 temporary_environment5
    temporary_environment6 temporary_environment7
    temporary_environment8 temporary_environment9
    temporary_environment10 final_temporary_environment
    memory0 memory1 memory2
    to_alias from_alias to_route from_route
    set_to set_iter set_end set_unrolled_count set_unrolled_end
    unrolled_loop tail_loop,
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0 to_alias Events.E0
      temporary_environment1 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment1 memory0 from_alias Events.E0
      temporary_environment2 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment2 memory0 to_route Events.E0
      temporary_environment3 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment3 memory0 from_route Events.E0
      temporary_environment4 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment4 memory0 set_to Events.E0
      temporary_environment5 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment5 memory0 set_iter Events.E0
      temporary_environment6 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment6 memory0 set_end Events.E0
      temporary_environment7 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment7 memory0 set_unrolled_count Events.E0
      temporary_environment8 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment8 memory0 set_unrolled_end Events.E0
      temporary_environment9 memory0 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment9 memory0 unrolled_loop Events.E0
      temporary_environment10 memory1 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment10 memory1 tail_loop Events.E0
      final_temporary_environment memory2 ClightBigstep.Out_normal ->
    ClightBigstep.exec_stmt function_entry ge environment
      temporary_environment0 memory0
      (unicode_copy_loop_object_body to_alias from_alias to_route from_route
        set_to set_iter set_end set_unrolled_count set_unrolled_end
        unrolled_loop tail_loop)
      Events.E0 final_temporary_environment memory2
      ClightBigstep.Out_normal.
Proof.
  intros function_entry ge environment.
  intros temporary_environment0 temporary_environment1.
  intros temporary_environment2 temporary_environment3.
  intros temporary_environment4 temporary_environment5.
  intros temporary_environment6 temporary_environment7.
  intros temporary_environment8 temporary_environment9.
  intros temporary_environment10 final_temporary_environment.
  intros memory0 memory1 memory2.
  intros to_alias from_alias to_route from_route.
  intros set_to set_iter set_end set_unrolled_count set_unrolled_end.
  intros unrolled_loop tail_loop.
  intros Hto_alias Hfrom_alias Hto_route Hfrom_route.
  intros Hset_to Hset_iter Hset_end Hset_unrolled_count.
  intros Hset_unrolled_end Hunrolled Htail.
  unfold unicode_copy_loop_object_body.
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hto_alias |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hfrom_alias |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hto_route |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hfrom_route |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hset_to |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hset_iter |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hset_end |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0);
    [exact Hset_unrolled_count |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0);
    [exact Hset_unrolled_end |].
  eapply ClightBigstep.exec_Sseq_1
    with (t1 := Events.E0) (t2 := Events.E0); [exact Hunrolled |].
  exact Htail.
Qed.

Lemma statement_sequence_right_execution_agreement_under_boolean_temp :
  forall identifier prefix left right,
    normal_temp_preserving identifier prefix ->
    statement_execution_agreement_under_boolean_temp identifier left right ->
    statement_execution_agreement_under_boolean_temp identifier
      (Clight.Ssequence prefix left)
      (Clight.Ssequence prefix right).
Proof.
  intros identifier prefix left right Hpreserve Hagree value Hboolean
    function_entry ge environment temporary_environment initial_memory
    trace final_temporary_environment final_memory outcome Hbinding.
  split; intro Hexec; inversion Hexec; subst.
  - eapply ClightBigstep.exec_Sseq_1.
    + eassumption.
    + assert (Hbinding1 : le1 ! identifier = Some (Values.Vint value)).
      { rewrite (Hpreserve function_entry ge environment
          temporary_environment initial_memory t1 le1 m1 H4).
        exact Hbinding. }
      apply (proj1 (Hagree value Hboolean function_entry ge environment
        le1 m1 t2 final_temporary_environment final_memory outcome
        Hbinding1)).
      eassumption.
  - eapply ClightBigstep.exec_Sseq_2; eassumption.
  - eapply ClightBigstep.exec_Sseq_1.
    + eassumption.
    + assert (Hbinding1 : le1 ! identifier = Some (Values.Vint value)).
      { rewrite (Hpreserve function_entry ge environment
          temporary_environment initial_memory t1 le1 m1 H4).
        exact Hbinding. }
      apply (proj2 (Hagree value Hboolean function_entry ge environment
        le1 m1 t2 final_temporary_environment final_memory outcome
        Hbinding1)).
      eassumption.
  - eapply ClightBigstep.exec_Sseq_2; eassumption.
Qed.

Lemma boolean_temp_early_return_execution_agreement :
  forall identifier result,
    statement_execution_agreement_under_boolean_temp identifier
      (Clight.Ssequence
        (Clight.Sifthenelse
          (Clight.Etempvar identifier Ctypesdefs.tint)
          (Clight.Sreturn (Some result))
          Clight.Sskip)
        (Clight.Sreturn (Some result)))
      (Clight.Sreturn (Some result)).
Proof.
  intros identifier result value Hboolean function_entry ge environment
    temporary_environment initial_memory trace final_temporary_environment
    final_memory outcome Hbinding.
  destruct Hboolean as [Hzero | Hone]; subst value; split; intro Hexec.
  - inversion Hexec; subst.
    + inversion H4; subst.
      inversion H6; subst.
      * rewrite Hbinding in H2. inversion H2; subst.
        simpl in H12. inversion H12; subst.
        inversion H13; subst. exact H9.
      * inversion H.
    + inversion H4; subst.
      inversion H6; subst.
      * rewrite Hbinding in H2. inversion H2; subst.
        simpl in H12. inversion H12; subst.
        inversion H13; subst. contradiction.
      * inversion H.
  - inversion Hexec; subst.
    eapply ClightBigstep.exec_Sseq_1 with
      (t1 := Events.E0) (t2 := Events.E0).
    + eapply ClightBigstep.exec_Sifthenelse
        with (v1 := Values.Vint Integers.Int.zero) (b := false).
      * apply Clight.eval_Etempvar. exact Hbinding.
      * reflexivity.
      * apply ClightBigstep.exec_Sskip.
    + assumption.
  - inversion Hexec; subst.
    + inversion H4; subst.
      inversion H6; subst.
      * rewrite Hbinding in H2. inversion H2; subst.
        simpl in H12. inversion H12; subst.
        inversion H13.
      * inversion H.
    + inversion H4; subst.
      inversion H6; subst.
      * rewrite Hbinding in H2. inversion H2; subst.
        simpl in H12. inversion H12; subst.
        exact H13.
      * inversion H.
  - inversion Hexec; subst.
    eapply ClightBigstep.exec_Sseq_2 with (t1 := Events.E0).
    + eapply ClightBigstep.exec_Sifthenelse
        with (v1 := Values.Vint Integers.Int.one) (b := true).
      * apply Clight.eval_Etempvar. exact Hbinding.
      * reflexivity.
      * assumption.
    + discriminate.
Qed.

Print Assumptions
  statement_sequence_right_execution_agreement_under_boolean_temp.
Print Assumptions boolean_temp_early_return_execution_agreement.
Print Assumptions statement_execution_agreement_refl.
Print Assumptions unicode_copy_cell_executes_load_cast_store.
Print Assumptions unicode_pointer_add_index.
Print Assumptions unicode_copy_indexed_cell_executes_load_cast_store.
Print Assumptions unicode_copy_four_indexed_executes_from_cells.
Print Assumptions unicode_copy_four_then_two_sets_executes.
Print Assumptions unicode_kind_assignment_body_executes.
Print Assumptions unicode_external_call_body_executes.
Print Assumptions unicode_external_result_call_body_executes.
Print Assumptions unicode_resource_outcome_code_is_boolean.
Print Assumptions unicode_realloc_prefix_capability_observes.
Print Assumptions unicode_realloc_prefix_result_pointer_valid.
Print Assumptions unicode_allocator_classifier_executes_memory_error.
Print Assumptions unicode_allocator_classifier_executes_success.
Print Assumptions unicode_same_kind_object_copy_body_executes_selected.
Print Assumptions unicode_while_executes_from_trace.
Print Assumptions unicode_copy_loop_object_body_executes.
Print Assumptions unicode_state_bitfield_eval_from_load.
Print Assumptions unicode_pointer_after_struct_from_typed_temp_eval.
Print Assumptions unicode_pointer_after_struct_from_cast_temp_eval.
Print Assumptions unicode_data_pointer_field_eval_from_load.
Print Assumptions unicode_data_route_body_executes.
Print Assumptions unicode_object_data_copy_body_executes.
