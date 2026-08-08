import json
globals_namespace = {}
builtins_namespace = {"answer": "updated-builtin-value"}
cached_projection = "stale-builtin-value"
generic = globals_namespace.get("answer", builtins_namespace["answer"])
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
