import json
class Operand(str):
    def __add__(self, other):
        return "plain-left-override"
    def __radd__(self, other):
        return "reflected-right-override"
    def __iadd__(self, other):
        return "inplace-left-override"
x = Operand('left')
generic = x + 'right'
fast_projection = str(x) + 'right'
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "mode": "plain",
                  "side": "left"}, sort_keys=True))
