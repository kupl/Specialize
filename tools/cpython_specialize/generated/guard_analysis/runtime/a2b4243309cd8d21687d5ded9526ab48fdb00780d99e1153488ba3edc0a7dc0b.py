import json
class Operand(list):
    def __iter__(self):
        return iter(["generic-iteration-item"])
operand = Operand(["physical-list-item"])
generic = list(operand)
fast_projection = list(list.__iter__(operand))
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
