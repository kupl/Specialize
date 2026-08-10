import json
class Operand(tuple):
    def __iter__(self):
        return iter(["generic-iteration-item"])
operand = Operand(("physical-tuple-item",))
generic = list(operand)
fast_projection = list(tuple.__iter__(operand))
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
