import json
class Container(set):
    def __contains__(self, item):
        return False
container = Container({7})
generic = 7 in container
fast_projection = set.__contains__(container, 7)
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "set",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
