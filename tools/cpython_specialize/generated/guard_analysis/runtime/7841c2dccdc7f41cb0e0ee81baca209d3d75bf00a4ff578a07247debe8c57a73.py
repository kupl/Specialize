import json
class Operand(int):
    def __eq__(self, other):
        return True
x = Operand(40)
base_operand = 2
generic = x == base_operand
fast_projection = int(x) == base_operand
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "int",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "left"}, sort_keys=True))
