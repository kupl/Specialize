import json
class Meta(type):
    pass
class C(metaclass=Meta):
    answer = "cached-class-value"
cached_projection = C.__dict__["answer"]
C.answer = "dynamic-class-value"
generic = C.answer
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
