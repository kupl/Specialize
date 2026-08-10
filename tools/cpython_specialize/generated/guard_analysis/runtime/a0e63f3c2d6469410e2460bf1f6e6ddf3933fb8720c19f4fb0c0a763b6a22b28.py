import json
class Operand(tuple):
    def __iter__(self):
        return self
    def __next__(self):
        return "generic-subtype-next"
operand = Operand(("physical-tuple-item",))
generic = next(iter(operand))
fast_projection = tuple.__getitem__(operand, 0)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "tuple"}, sort_keys=True))
