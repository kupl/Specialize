import json
namespace = {"answer": "current-global-value"}
cached_projection = "stale-global-value"
generic = namespace["answer"]
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
