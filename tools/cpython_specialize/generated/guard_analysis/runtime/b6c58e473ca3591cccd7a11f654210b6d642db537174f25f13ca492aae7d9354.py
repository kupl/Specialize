import json
class Operand(list):
    def __iter__(self):
        return self
    def __next__(self):
        return "generic-subtype-next"
operand = Operand(["physical-list-item"])
generic = next(iter(operand))
fast_projection = list.__getitem__(operand, 0)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "list"}, sort_keys=True))
