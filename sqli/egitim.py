"""Veri hazırlama, model tanımları ve değerlendirme."""
import re
import time

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, fbeta_score, f1_score,
                             matthews_corrcoef, precision_score, recall_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

from .metin import normalize, sablon
from .ozellikler import ElleOzellikler

TOHUM = 42


def veri_yukle(yol):
    v = pd.read_csv(yol, keep_default_na=False)
    v.columns = ["sorgu", "etiket"]
    v["etiket"] = v["etiket"].astype(int)
    return v


def temizle(v):
    """Temizlenmiş veriyi ve her adımda silinen satır sayısını döndürür."""
    v, silinen = v.copy(), {}
    anahtar = v["sorgu"].map(normalize)      # modelin gördüğü metin

    def uygula(ad, maske):
        nonlocal v, anahtar
        silinen[ad] = int(maske.sum())
        v, anahtar = v[~maske], anahtar[~maske]

    uygula("Boş satır", anahtar == "")
    uygula("Excel hatası (#NAME?)", v["sorgu"].str.lower() == "#name?")
    # Aynı metin iki sınıfta da geçiyorsa azınlıkta kalan etiket silinir (eşitlikte ikisi de)
    pay = v.groupby([anahtar, "etiket"])["sorgu"].transform("size") / v.groupby(anahtar)["sorgu"].transform("size")
    uygula("Çelişkili etiket (azınlık)", pay <= 0.5)
    uygula("Saldırı etiketli, en fazla 2 karakter", (v["etiket"] == 1) & (anahtar.str.len() <= 2))
    uygula("Normalize edilince aynı olan", anahtar.duplicated())
    v = v.reset_index(drop=True)
    v["sablon"] = v["sorgu"].map(sablon)
    return v, silinen


def egitim_test_bol(v):
    """Aynı şablon hem eğitimde hem testte bulunamaz (yaklaşık %80/%20)."""
    bolucu = StratifiedGroupKFold(5, shuffle=True, random_state=TOHUM)
    return next(bolucu.split(v["sorgu"], v["etiket"], v["sablon"]))


def tfidf(on_isleme=normalize):
    return TfidfVectorizer(analyzer="char", ngram_range=(1, 4), min_df=5, max_features=20000,
                           sublinear_tf=True, preprocessor=on_isleme, dtype=np.float32)


def _birlesik():
    return FeatureUnion([("tfidf", tfidf()),
                         ("elle", Pipeline([("cikar", ElleOzellikler()), ("olcek", StandardScaler())]))])


def modeller():
    return {
        "Naive Bayes": Pipeline([("ozellik", tfidf()), ("model", MultinomialNB(alpha=0.1))]),
        "Lojistik Regresyon": Pipeline([("ozellik", _birlesik()),
            ("model", LogisticRegression(alpha=0.2, max_iter=2000, class_weight="balanced"))]),
        "Doğrusal SVM": Pipeline([("ozellik", _birlesik()),
            ("model", CalibratedClassifierCV(LinearSVC(C=0.1, class_weight="balanced", max_iter=5000), cv=3))]),
        "Random Forest": Pipeline([("ozellik", _birlesik()),
            ("model", RandomForestClassifier(200, min_samples_leaf=2, class_weight="balanced_subsample",
                                             n_jobs=-1, random_state=TOHUM))]),
        "Gradient Boosting": Pipeline([("ozellik", ElleOzellikler()),
            ("model", HistGradientBoostingClassifier(random_state=TOHUM))]),
    }


def olc(y, p, esik=0.5):
    t = (np.asarray(p) >= esik).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, t, labels=[0, 1]).ravel()
    r = {"dogruluk": (tp + tn) / len(t), "kesinlik": precision_score(y, t, zero_division=0),
            "duyarlilik": recall_score(y, t), "f1": f1_score(y, t), "f2": fbeta_score(y, t, beta=2),
            "mcc": matthews_corrcoef(y, t), "roc_auc": roc_auc_score(y, p),
            "pr_auc": average_precision_score(y, p), "yanlis_alarm_orani": fp / (fp + tn),
            "tn": tn, "fp": fp, "fn": fn, "tp": tp}
    return {k: int(d) if k in ("tn", "fp", "fn", "tp") else float(d) for k, d in r.items()}


def egit(model, v, ek=None):
    """Modeli eğitir. ek: yalnızca eğitime eklenen örnekler."""
    if ek is not None:
        v = pd.concat([v[["sorgu", "etiket"]], ek], ignore_index=True)
    return clone(model).fit(v["sorgu"], v["etiket"])


def _kat(model, v, e, d, ek):
    m = egit(model, v.iloc[e], ek)
    return olc(v["etiket"].iloc[d], m.predict_proba(v["sorgu"].iloc[d])[:, 1])


def capraz_dogrula(model, v, ek=None, kat=5):
    """Gruplu k-kat çapraz doğrulama. Doğrulama katlarında yalnızca gerçek veri bulunur."""
    bolucu = StratifiedGroupKFold(kat, shuffle=True, random_state=TOHUM)
    return Parallel(n_jobs=kat)(delayed(_kat)(model, v, e, d, ek)
                                for e, d in bolucu.split(v["sorgu"], v["etiket"], v["sablon"]))


def tek_sorgu_ms(model, sorgular, n=60):
    """Tek tek tahminde ortanca süre (ms)."""
    sure = []
    for s in list(sorgular)[:n]:
        t = time.perf_counter()
        model.predict_proba([s])
        sure.append((time.perf_counter() - t) * 1000)
    return float(np.median(sure))


def gizle(sorgu, yontem, rng):
    """Test için saldırının anlamını bozmadan görünümünü değiştirir."""
    if yontem == "Rastgele büyük/küçük harf":
        return "".join(c.upper() if rng.random() < .5 else c.lower() for c in sorgu)
    if yontem == "Boşluk yerine /**/":
        return re.sub(r"\s+", "/**/", sorgu.strip())
    if yontem == "URL kodlama":
        return "".join(c if c.isalnum() else f"%{ord(c):02X}" for c in sorgu if ord(c) < 128)
    return sorgu
