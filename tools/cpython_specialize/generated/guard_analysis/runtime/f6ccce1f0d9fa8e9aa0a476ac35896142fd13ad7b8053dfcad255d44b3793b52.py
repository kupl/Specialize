import json
class Operand(float):
    def __rsub__(self, other):
        return "subtract-right-override"
x = Operand(2.0)
generic = 40.0 - x
fast_projection = 40.0 - float(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
