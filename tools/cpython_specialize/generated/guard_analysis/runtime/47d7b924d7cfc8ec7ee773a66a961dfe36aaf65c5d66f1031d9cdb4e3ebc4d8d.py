import json
class C:
    def __getattr__(self, name):
        return "user-getattribute-result"
owner = C()
owner.answer = "cached-instance-value"
del owner.answer
cached_projection = None
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
