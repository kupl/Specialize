import json
globals_namespace = {"answer": "new-global-shadow"}
builtins_namespace = {"answer": "cached-builtin-value"}
cached_projection = builtins_namespace["answer"]
generic = globals_namespace.get("answer", builtins_namespace["answer"])
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
