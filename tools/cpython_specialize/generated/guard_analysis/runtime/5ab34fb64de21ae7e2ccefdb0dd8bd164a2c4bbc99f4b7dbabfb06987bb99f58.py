import json
class C:
    pass
owner = C()
owner.other = "stale-hint-value"
owner.answer = "generic-answer-value"
cached_projection = list(owner.__dict__.values())[0]
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
