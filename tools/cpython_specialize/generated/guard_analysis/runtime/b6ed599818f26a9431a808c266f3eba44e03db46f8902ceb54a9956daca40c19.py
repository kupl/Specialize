import json
class C:
    answer = "cached-class-descriptor"
owner = C()
cached_projection = C.__dict__["answer"]
owner.answer = "instance-dict-result"
generic = owner.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
