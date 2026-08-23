import json
class Container(list):
    def __getitem__(self, key):
        return "subclass-getitem-override"
container = Container([7])
key = slice(0, 1)
generic = container[key]
fast_projection = list.__getitem__(container, key)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "list-slice"}, sort_keys=True))
