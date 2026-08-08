import json
class Operand(str):
    def __bool__(self):
        return False
x = Operand("nonempty")
generic = bool(x)
fast_projection = str.__len__(x) != 0
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "string",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
