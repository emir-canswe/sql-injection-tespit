"""Ham sorguyu modele uygun hale getiren metin dönüşümleri."""
import html
import re

_YUZDE = re.compile(r"%(0[09ad]|[2-7][0-9a-f])", re.I)
_YORUM_ARASI = re.compile(r"/\*.*?\*/", re.S)


def coz(metin):
    """URL ve HTML kodlamasını çözer (iki kat kodlamaya kadar).

    Yalnızca ASCII karşılığı olan %XX dizileri çözülür; böylece LIKE '%ca%'
    gibi normal ifadeler bozulmaz.
    """
    for _ in range(2):
        yeni = metin
        if _YUZDE.search(yeni):
            if not re.search(r"\s", yeni):
                yeni = yeni.replace("+", " ")
            yeni = _YUZDE.sub(lambda m: chr(int(m.group(1), 16)), yeni)
        yeni = html.unescape(yeni)
        if yeni == metin:
            break
        metin = yeni
    return metin.replace("\x00", "")


def normalize(metin):
    """Anlamı değiştirmeyen farkları siler.

    Veri setinde saldırılar neredeyse hep küçük harfli ve parantez çevresinde
    fazladan boşluklu. Bunlar silinmezse model saldırıyı değil, verinin
    toplanma biçimini öğrenir.
    """
    m = coz(str(metin)).lower()
    m = _YORUM_ARASI.sub(" ", m)                      # un/**/ion -> araya boşluk
    m = re.sub(r"\d+(?:\.\d+)?(?:e[+-]?\d+)?", "0", m)  # sayıların değeri önemsiz
    m = re.sub(r"\s+", " ", m)
    m = re.sub(r"\s*([^\w\s])\s*", r"\1", m)          # noktalama çevresi boşluksuz
    return m.strip()


def sablon(metin):
    """Aynı kalıbın kopyalarını tek anahtarda toplar (veri bölme için)."""
    m = normalize(metin)
    m = re.sub(r"0x[0-9a-f]+", "H", m)
    return re.sub(r"(['\"%])[a-z]{4}(?=['\"%]|$)", r"\1R", m)
