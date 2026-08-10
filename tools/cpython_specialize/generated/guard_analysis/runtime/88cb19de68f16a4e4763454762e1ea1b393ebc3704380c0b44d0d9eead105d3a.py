import json
class C:
    def answer(self):
        return "cached-class-descriptor"
owner = C()
cached_projection = C.__dict__["answer"](owner)
C.answer = property(lambda self: "updated-descriptor-result")
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
