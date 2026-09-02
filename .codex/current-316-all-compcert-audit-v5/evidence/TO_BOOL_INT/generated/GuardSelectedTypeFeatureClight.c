extern unsigned int cris_type_feature_rhs(void);

unsigned int cris_guard_selected_type_feature(void)
{
    return ((((( 0 | 0) | (1UL << 10) | (1UL << 24) | (1UL << 22)) & (( 1UL << 14 ))) != 0) &&
            cris_type_feature_rhs());
}
