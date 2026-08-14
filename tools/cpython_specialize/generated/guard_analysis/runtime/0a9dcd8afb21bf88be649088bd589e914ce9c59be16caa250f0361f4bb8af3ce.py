import json
class Operand(str):
    def __add__(self, other):
        return "plain-left-override"
    def __radd__(self, other):
        return "reflected-right-override"
    def __iadd__(self, other):
        return "inplace-left-override"
x = Operand('right')
owner = 'left'
owner += x
generic = owner
fast_projection = 'left' + str(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "mode": "inplace",
                  "side": "right"}, sort_keys=True))
