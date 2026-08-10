import json
class Target:
    def __init__(self):
        self.value = "cached-init"
cached_init = Target.__init__
def updated_init(self):
    self.value = "updated-init"
Target.__init__ = updated_init
generic_thunk = lambda: Target().value
def cached_projection():
    instance = Target.__new__(Target)
    cached_init(instance)
    return instance.value
fast_thunk = cached_projection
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
                  "removed": "type-version"}, sort_keys=True))
