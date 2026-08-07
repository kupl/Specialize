import json
class Meta(type):
    def __getattribute__(cls, name):
        if name == "answer":
            return "metaclass-descriptor-result"
        return super().__getattribute__(name)
class C(metaclass=Meta):
    answer = "cached-class-value"
generic = C.answer
cached_projection = C.__dict__["answer"]
print(json.dumps({"diverges": generic != cached_projection,
                  "cached_projection": cached_projection,
                  "generic": generic}, sort_keys=True))
