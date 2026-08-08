import json
class Operand(float):
    def __eq__(self, other):
        return True
x = Operand(40.0)
base_operand = 2.0
generic = x == base_operand
fast_projection = float(x) == base_operand
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "float",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "left"}, sort_keys=True))
