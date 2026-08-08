import json
class Operand:
    def __bool__(self):
        return False
operand = Operand()
generic = bool(operand)
cached_projection = True
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
