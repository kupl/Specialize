import json
class C:
    def __getattribute__(self, name):
        if name == "answer":
            return "cached-getattribute-result"
        return super().__getattribute__(name)
owner = C()
cached_getattribute = C.__dict__["__getattribute__"]
def updated_getattribute(self, name):
    if name == "answer":
        return "updated-getattribute-result"
    return object.__getattribute__(self, name)
C.__getattribute__ = updated_getattribute
cached_projection = cached_getattribute(owner, "answer")
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
