import json
builtin = type
self_value = object()
argument = [7]
generic_thunk = lambda: builtin(self_value, argument)
fast_thunk = lambda: builtin(argument)
def observe(thunk):
    try:
        return ["returned", repr(thunk())]
    except Exception as error:
        return ["raised", type(error).__name__]
generic = observe(generic_thunk)
fast_projection = observe(fast_thunk)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "type",
                  "removed": "self-null"}, sort_keys=True))
