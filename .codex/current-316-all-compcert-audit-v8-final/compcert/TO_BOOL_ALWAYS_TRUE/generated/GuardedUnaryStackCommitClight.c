void *_CRISFastStackCommit(
    void **stack_pointer, void *result, int selected_true)
{
    stack_pointer[-1] = result;
    return stack_pointer[-1];
}

void *_CRISGenericStackCommit(
    void **stack_pointer, void *result, int selected_true)
{
    stack_pointer -= 1;
    stack_pointer[0] = result;
    stack_pointer += 1;
    return stack_pointer[-1];
}

void **_CRISFastCleanupFrameContext(
    void ***frame_stackpointer_cell,
    void **entry_stack_pointer)
{
    *frame_stackpointer_cell = entry_stack_pointer;
    return entry_stack_pointer - 1;
}

void **_CRISGenericCleanupFrameContext(
    void ***frame_stackpointer_cell,
    void **entry_stack_pointer)
{
    *frame_stackpointer_cell = entry_stack_pointer - 1;
    return entry_stack_pointer - 1;
}
