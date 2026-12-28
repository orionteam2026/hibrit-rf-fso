from pathlib import Path
import copy

import numpy as np
import yaml

PROJE_KOKU = Path(__file__).resolve().parents[1]
VARSAYILAN_AYAR = PROJE_KOKU / "config" / "parametreler.yaml"
SONUC_KLASORU = PROJE_KOKU / "sonuclar"


def ayar_oku(yol=VARSAYILAN_AYAR):
    with open(yol, encoding="utf-8") as f:
        return yaml.safe_load(f)


def kopyala(ayar):
    return copy.deepcopy(ayar)


def db2lin(x):
    return 10.0 ** (np.asarray(x, dtype=float) / 10.0)


def lin2db(x):
    return 10.0 * np.log10(np.maximum(np.asarray(x, dtype=float), 1e-30))


def dbm2watt(x_dbm):
    return 1e-3 * db2lin(x_dbm)
