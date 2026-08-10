import json
class Target:
    def __init__(self, argument):
        self.value = argument
self_value = object()
argument = "argument"
generic_thunk = lambda: Target(self_value, argument).value
fast_thunk = lambda: Target(argument).value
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
                  "removed": "self-null"}, sort_keys=True))
