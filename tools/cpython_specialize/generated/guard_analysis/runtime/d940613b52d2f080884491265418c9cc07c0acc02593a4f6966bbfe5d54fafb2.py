import json
import types
module = types.ModuleType("guard_projection")
module.answer = "cached-module-value"
cached_projection = module.__dict__["answer"]
module.answer = "updated-module-value"
generic = module.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
