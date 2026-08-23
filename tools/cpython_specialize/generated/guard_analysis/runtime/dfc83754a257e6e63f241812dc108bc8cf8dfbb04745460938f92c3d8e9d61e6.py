import json
class Globals(dict):
    def __getitem__(self, name):
        if name == "answer":
            return "mapping-global-value"
        return super().__getitem__(name)
namespace = Globals(answer="raw-global-value")
generic = eval("answer", namespace)
cached_projection = dict.__getitem__(namespace, "answer")
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
