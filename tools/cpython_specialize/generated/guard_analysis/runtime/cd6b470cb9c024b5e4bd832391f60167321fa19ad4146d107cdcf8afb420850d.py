import json
class Operand(list):
    def __bool__(self):
        return False
x = Operand([1])
generic = bool(x)
fast_projection = list.__len__(x) != 0
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "list",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
