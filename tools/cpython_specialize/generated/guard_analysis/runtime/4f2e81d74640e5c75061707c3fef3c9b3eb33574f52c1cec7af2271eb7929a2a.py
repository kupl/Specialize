import json
builtin = tuple
argument = [7]
def replacement(value):
    return "replacement-callable-result"
generic_thunk = lambda: replacement(argument)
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
                  "kind": "tuple",
                  "removed": "callable-identity"}, sort_keys=True))
