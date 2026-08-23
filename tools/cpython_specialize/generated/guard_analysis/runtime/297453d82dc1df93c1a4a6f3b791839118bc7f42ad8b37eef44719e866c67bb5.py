import json
x = object()
generic = bool(x)
fast_projection = 'non-bool:' + type(x).__name__
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "bool",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
