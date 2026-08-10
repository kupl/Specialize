import json
class Operand(str):
    def __eq__(self, other):
        return True
x = Operand('two')
base_operand = 'forty'
generic = base_operand == x
fast_projection = base_operand == str(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "string",
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "side": "right"}, sort_keys=True))
