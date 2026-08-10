import json
class Operand(str):
    def __eq__(self, other):
        return True
x = Operand('forty')
base_operand = 'two'
generic = x == base_operand
fast_projection = str(x) == base_operand
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "string",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "left"}, sort_keys=True))
