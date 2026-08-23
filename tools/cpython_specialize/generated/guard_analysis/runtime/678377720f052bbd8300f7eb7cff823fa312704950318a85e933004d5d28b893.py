import json
class Container(dict):
    def __contains__(self, item):
        return False
container = Container({7: 'present'})
generic = 7 in container
fast_projection = dict.__contains__(container, 7)
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "dict",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
