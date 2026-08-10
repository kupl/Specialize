import json
builtin = abs
arguments = (-7, 9)
generic_thunk = lambda: builtin(*arguments)
fast_thunk = lambda: builtin(arguments[0])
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
                  "variant": "builtin-o",
                  "removed": "arity"}, sort_keys=True))
