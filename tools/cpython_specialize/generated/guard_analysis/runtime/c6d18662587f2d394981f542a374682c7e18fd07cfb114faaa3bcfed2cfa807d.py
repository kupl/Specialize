import json
import types
module = types.ModuleType("guard_projection")
module.__getattr__ = lambda name: "module-getattr-result"
cached_projection = None
generic = module.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
