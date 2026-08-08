import json
class Container(tuple):
    def __getitem__(self, key):
        return "subclass-getitem-override"
container = Container((7,))
key = 0
generic = container[key]
fast_projection = tuple.__getitem__(container, key)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "tuple-int"}, sort_keys=True))
