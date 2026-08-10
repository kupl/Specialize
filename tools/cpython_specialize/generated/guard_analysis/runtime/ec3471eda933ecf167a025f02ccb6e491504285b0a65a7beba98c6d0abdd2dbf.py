import json
class CachedTarget:
    def __init__(self, argument):
        self.value = "cached-init:" + argument
def replacement(argument):
    return "replacement-callable:" + argument
argument = "argument"
generic_thunk = lambda: replacement(argument)
fast_thunk = lambda: CachedTarget(argument).value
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
                  "removed": "callable-type"}, sort_keys=True))
