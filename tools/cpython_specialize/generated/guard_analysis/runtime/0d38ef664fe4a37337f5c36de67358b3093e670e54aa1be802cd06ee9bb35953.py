import json
class Operand(float):
    def __mul__(self, other):
        return "multiply-left-override"
x = Operand(40.0)
generic = x * 2.0
fast_projection = float(x) * 2.0
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
