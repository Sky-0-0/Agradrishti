import orjson
from Utilities import Configuration, Logger, Timer

class Normalization:
    def __init__(self):
        self._Log, self._T, self._Statics = Logger("Normalization"), Timer(), {}

        for N, (P, PK, *_) in Configuration["FS"].items():
            if PK is None: continue
            with open(P, "rb") as F: self._Statics[N] = (orjson.loads(F.read()), N)
        self._Log.Step("Schema Ingestion and Ravel: %s", self._T.Split())

    def Run(self): NotImplementedError

if __name__ == "__main__": Normalization().Run()
