import json
class Operand(int):
    def __eq__(self, other):
        return True
x = Operand(2)
base_operand = 40
generic = base_operand == x
fast_projection = base_operand == int(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "int",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "right"}, sort_keys=True))
