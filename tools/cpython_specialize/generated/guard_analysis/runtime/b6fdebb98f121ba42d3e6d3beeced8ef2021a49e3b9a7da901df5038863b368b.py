import json
builtin = abs
argument = -7
def exhausted_generic_call():
    raise RecursionError("modeled exhausted C-call recursion budget")
generic_thunk = exhausted_generic_call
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
                  "variant": "builtin-o",
                  "removed": "recursion"}, sort_keys=True))
