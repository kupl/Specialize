typedef struct {
    unsigned int version;
    unsigned long selected_fields_fingerprint;
} _CRISCallVersionState;

typedef struct {
    unsigned int version;
    unsigned long installed_fields_fingerprint;
} _CRISCallVersionCache;

typedef struct {
    unsigned int cached_version;
    unsigned int live_version;
    unsigned long selected_fields_fingerprint;
    int guard_succeeded;
} _CRISCallVersionObservation;

extern void _CRISUnselectedCallVersionRoute(
    _CRISCallVersionState *state,
    _CRISCallVersionObservation *out);

void _CRISInstallCallVersionCache(
    _CRISCallVersionState *state, _CRISCallVersionCache *cache)
{
    cache->version = state->version;
    cache->installed_fields_fingerprint =
        state->selected_fields_fingerprint;
}

void _CRISClearAndMutateCallSelectedField(
    _CRISCallVersionState *state, unsigned long new_fingerprint)
{
    state->version = 1U;
    state->selected_fields_fingerprint = new_fingerprint;
}

void _CRISFastCallVersionGuard(
    _CRISCallVersionCache *cache, _CRISCallVersionState *state,
    _CRISCallVersionObservation *out)
{
    out->cached_version = cache->version;
    out->live_version = state->version;
    out->selected_fields_fingerprint = state->selected_fields_fingerprint;
    out->guard_succeeded = state->version == cache->version;
}

void _CRISGenericCallVersionGuard(
    _CRISCallVersionCache *cache, _CRISCallVersionState *state,
    _CRISCallVersionObservation *out)
{
    if (1) {
        out->cached_version = cache->version;
    out->live_version = state->version;
    out->selected_fields_fingerprint = state->selected_fields_fingerprint;
    out->guard_succeeded = state->version == cache->version;
    }
    else {
        _CRISUnselectedCallVersionRoute(state, out);
    }
}
