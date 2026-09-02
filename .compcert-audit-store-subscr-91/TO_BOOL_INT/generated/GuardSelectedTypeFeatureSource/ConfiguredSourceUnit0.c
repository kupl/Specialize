void _PyType_HasFeature(void *type, void *feature)
{
    return ((type->tp_flags) & feature) != 0;
}
