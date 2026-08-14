import json
class CachedTarget:
    pass
def exhausted_generic_call():
    raise RecursionError("modeled exhausted two-frame recursion budget")
generic_thunk = exhausted_generic_call
fast_thunk = lambda: type(CachedTarget()).__name__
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
                  "removed": "recursion"}, sort_keys=True))
