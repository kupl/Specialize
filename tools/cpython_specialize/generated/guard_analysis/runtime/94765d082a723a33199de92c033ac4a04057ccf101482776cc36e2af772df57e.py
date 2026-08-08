import json
class C:
    pass
owner = C()
owner.answer = "cached-instance-value"
cached_projection = owner.__dict__["answer"]
C.answer = property(lambda self: "descriptor-result")
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
