import json
import types
class CustomModule(types.ModuleType):
    def __getattribute__(self, name):
        if name == "answer":
            return "user-getattro-result"
        return super().__getattribute__(name)
module = CustomModule("guard_projection")
module.__dict__["answer"] = "cached-module-value"
cached_projection = module.__dict__["answer"]
generic = module.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
