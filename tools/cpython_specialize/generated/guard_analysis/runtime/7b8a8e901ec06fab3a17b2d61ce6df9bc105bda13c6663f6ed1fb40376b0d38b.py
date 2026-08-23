import json
class Container(dict):
    def __getitem__(self, key):
        return "custom-mp-subscript"
container = Container({"key": "base-dict-subscript"})
generic = container["key"]
fast_projection = dict.__getitem__(container, "key")
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
