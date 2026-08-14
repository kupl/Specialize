import json
class Operand(int):
    def __bool__(self):
        return False
x = Operand(1)
generic = bool(x)
fast_projection = int(x) != 0
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "int",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
