import json
x = object()
generic = bool(x)
fast_projection = False
print(json.dumps({"diverges": generic != fast_projection,
                  "domain": "none",
                  "fast_projection": fast_projection,
                  "generic": generic}, sort_keys=True))
