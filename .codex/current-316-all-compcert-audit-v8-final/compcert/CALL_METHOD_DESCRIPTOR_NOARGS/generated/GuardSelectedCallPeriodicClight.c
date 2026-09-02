extern int check_periodics_at_end(void *tstate, void *frame);

int _CRISFast(void *tstate, void *frame)
{
    int err = check_periodics_at_end(tstate, frame);
    if (err != 0) {
        return err;
    }
    return 0;
}

int _CRISGeneric(void *tstate, void *frame)
{
    int err = check_periodics_at_end(tstate, frame);
    if (err != 0) {
        return err;
    }
    return 0;
}
