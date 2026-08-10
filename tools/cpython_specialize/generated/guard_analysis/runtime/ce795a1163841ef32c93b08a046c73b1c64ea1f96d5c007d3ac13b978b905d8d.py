import json
class C:
    @property
    def answer(self):
        return "cached-property-result"
owner = C()
cached_getter = C.__dict__["answer"].fget
C.answer = property(lambda self: "updated-property-result")
cached_projection = cached_getter(owner)
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
