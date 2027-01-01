"""Alan bilgisine dayalı, elle tasarlanmış sayısal özellikler."""
import re

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

from .metin import coz

_ESIT = re.compile(r"""(['"]?)\b(\w+)\b\1?\s*(?:=|\blike\b)\s*(['"]?)\2\b""")
_DESENLER = {
    "yorum_isareti": re.compile(r"--|/\*|#\s*$"),
    "union_select": re.compile(r"\bunion\b.{0,20}\bselect\b", re.S),
    "or_and": re.compile(r"\b(?:or|and)\b|\|\||&&"),
    "zaman_fonksiyonu": re.compile(r"\b(?:sleep|pg_sleep|benchmark|waitfor|receive_message)\b"),
    "sistem_nesnesi": re.compile(r"information_schema|sysobjects|sysusers|all_users|sqlite_master|@@\w+|xp_\w+|utl_\w+"),
    "char_hex": re.compile(r"\bch(?:a)?r\s*\(|0x[0-9a-f]{4,}"),
    "yigin_sorgu": re.compile(r";\s*(?:drop|delete|insert|update|alter|create|exec|shutdown|select|declare)\b"),
}
OZELLIK_ADLARI = ["uzunluk_log", "tek_tirnak", "cift_tirnak", "tek_sayida_tirnak", "parantez",
                  "parantez_dengesiz", "noktalama_orani", "rakam_orani", "esit_iki_taraf",
                  "sql_ile_basliyor"] + list(_DESENLER)


def _cikar(ham):
    m = coz(str(ham)).lower()
    n = max(len(m), 1)
    tek, cift = m.count("'"), m.count('"')
    ac, kapa = m.count("("), m.count(")")
    return [
        np.log1p(len(re.sub(r"\s+", " ", m))), min(tek, 10), min(cift, 10),
        float(tek % 2 or cift % 2), min(ac + kapa, 20), float(ac != kapa),
        sum(not c.isalnum() and not c.isspace() for c in m) / n,
        sum(c.isdigit() for c in m) / n,
        float(bool(_ESIT.search(m))),
        float(bool(re.match(r"\s*(?:select|insert|update|delete|create)\b", m))),
    ] + [float(bool(d.search(m))) for d in _DESENLER.values()]


class ElleOzellikler(BaseEstimator, TransformerMixin):
    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return np.array([_cikar(x) for x in X], dtype=float)

    def get_feature_names_out(self, _=None):
        return np.array(OZELLIK_ADLARI)
