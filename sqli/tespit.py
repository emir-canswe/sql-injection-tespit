"""Kaydedilmiş modelle tahmin, açıklama ve tehlike seviyesi."""
import re
import time

import joblib
import numpy as np

from .metin import coz
from .unsurlar import unsur_bul

SEVIYELER = ["Güvenli", "Düşük", "Orta", "Yüksek", "Kritik"]
EN_FAZLA_PARCA = 60


def seviye_belirle(olasilik, unsurlar):
    """0-4 arası tehlike seviyesi.

    Saldırı kararı modelden, ciddiyet ise saldırının neye yol açabileceğinden gelir.
    Model temiz dediği halde güçlü bir kalıp varsa sonuç "Düşük" olur ve incelenmesi istenir.
    """
    en_agir = max((u["agirlik"] for u in unsurlar), default=0)
    if olasilik >= 0.5:
        return max(2, en_agir)
    return 1 if en_agir >= 3 or olasilik >= 0.3 else 0


def _logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


class Dedektor:
    def __init__(self, model_yolu):
        self.model = joblib.load(model_yolu)
        self.model.predict_proba(["ısınma"])

    def olasilik(self, sorgular):
        return self.model.predict_proba(sorgular)[:, 1]

    def on_kontrol(self, sorgu):
        """Yazarken çağrılan hafif kontrol: açıklama üretmez, kayıt tutmaz."""
        p = float(self.olasilik([sorgu])[0])
        unsurlar = unsur_bul(coz(sorgu))
        s = seviye_belirle(p, unsurlar)
        return {"saldiri": p >= 0.5, "olasilik": round(p, 4), "seviye": s, "seviye_adi": SEVIYELER[s],
                "unsurlar": list(dict.fromkeys(u["ad"] for u in unsurlar))}

    def _parca_etkileri(self, metin, p):
        """Her parçayı silip olasılığın ne kadar düştüğünü ölçer (occlusion)."""
        parcalar = re.findall(r"\s+|\w+|[^\w\s]+", metin)
        dolu = [i for i, x in enumerate(parcalar) if not x.isspace()]
        etki = np.zeros(len(parcalar))
        if len(dolu) > 1:
            gruplar = np.array_split(dolu, min(len(dolu), EN_FAZLA_PARCA))
            eksik = ["".join("" if i in set(g) else x for i, x in enumerate(parcalar)) for g in gruplar]
            dusus = np.maximum(_logit(p) - _logit(self.olasilik(eksik)), 0)
            if dusus.max() > 0.1:
                for g, d in zip(gruplar, dusus / dusus.max()):
                    etki[g] = d
        return [{"metin": x, "etki": round(float(e), 3)} for x, e in zip(parcalar, etki)]

    def analiz(self, sorgu):
        t = time.perf_counter()
        metin = coz(sorgu)
        p = float(self.olasilik([sorgu])[0])
        saldiri = p >= 0.5
        bulunan = unsur_bul(metin)
        s = seviye_belirle(p, bulunan)

        parcalar = (self._parca_etkileri(metin, p) if saldiri
                    else [{"metin": x, "etki": 0.0} for x in re.findall(r"\s+|\w+|[^\w\s]+", metin)])
        konum = 0
        for x in parcalar:
            bas, konum = konum, konum + len(x["metin"])
            x["kalip"] = any(u["bas"] < konum and bas < u["son"] for u in bulunan)

        tekil = {}
        for u in sorted(bulunan, key=lambda u: -u["agirlik"]):
            kayit = tekil.setdefault(u["kimlik"], {k: u[k] for k in ("kimlik", "ad", "aciklama", "agirlik")} | {"ornekler": []})
            if u["metin"] not in kayit["ornekler"]:
                kayit["ornekler"].append(u["metin"])
        return {"sorgu": sorgu, "cozulmus": metin if metin != sorgu else None, "saldiri": saldiri,
                "olasilik": round(p, 4), "guven": round(max(p, 1 - p), 4), "seviye": s,
                "seviye_adi": SEVIYELER[s], "unsurlar": list(tekil.values()), "parcalar": parcalar,
                "incelenmeli": not saldiri and s > 0,
                "sure_ms": round((time.perf_counter() - t) * 1000, 1)}
