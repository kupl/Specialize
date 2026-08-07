import json
class R(int):
    def __radd__(self, other):
        return "right-override"
x = R(2)
generic = 40 + x
fast_projection = 40 + int(x)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
