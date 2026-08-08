import json
class Builtins(dict):
    def __getitem__(self, name):
        if name == "answer":
            return "mapping-builtin-value"
        return super().__getitem__(name)
builtins_namespace = Builtins(answer="raw-builtin-value")
namespace = {"__builtins__": builtins_namespace}
generic = eval("answer", namespace)
cached_projection = dict.__getitem__(builtins_namespace, "answer")
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
