import json
class Container(str):
    def __getitem__(self, key):
        return "subclass-getitem-override"
container = Container('a')
key = 0
generic = container[key]
fast_projection = str.__getitem__(container, key)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "ustr-int"}, sort_keys=True))
