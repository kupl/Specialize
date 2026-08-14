import json
container = (10, 20, 30)
index = -1
generic = container[index]
raw_compact_digit = abs(index)
fast_projection = tuple.__getitem__(container, raw_compact_digit)
print(json.dumps({"diverges": generic != fast_projection,
                  "fast_projection": fast_projection,
                  "generic": generic,
                  "kind": "tuple-int",
                  "raw_compact_digit": raw_compact_digit}, sort_keys=True))
