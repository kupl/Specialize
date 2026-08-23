import json
class Operand:
    def __add__(self, other):
        return "current-generic-dispatch"
generic = Operand() + Operand()
cached_projection = "stale-descriptor-action"
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
