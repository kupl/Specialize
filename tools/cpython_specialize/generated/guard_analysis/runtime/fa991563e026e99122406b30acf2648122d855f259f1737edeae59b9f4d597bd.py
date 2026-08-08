import json
class Operand(int):
    def __mul__(self, other):
        return "multiply-left-override"
x = Operand(40)
generic = x * 2
fast_projection = int(x) * 2
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
