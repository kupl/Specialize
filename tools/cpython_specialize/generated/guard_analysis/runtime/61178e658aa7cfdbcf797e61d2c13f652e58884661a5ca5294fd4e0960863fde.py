import json
class L(int):
    def __add__(self, other):
        return "left-override"
x = L(40)
generic = x + 2
fast_projection = int(x) + 2
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
