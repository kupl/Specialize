import json
class Operand(float):
    def __eq__(self, other):
        return True
x = Operand(2.0)
base_operand = 40.0
generic = base_operand == x
fast_projection = base_operand == float(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "float",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "right"}, sort_keys=True))
