"""Şüpheli unsurları adlandıran kalıplar.

Bu kalıplar saldırı olup olmadığına KARAR VERMEZ, kararı model verir. Kullanıcıya
açıklama sunmak ve tehlike seviyesini belirlemek için kullanılırlar.
"""
import re

B = r"(?:\s|/\*.*?\*/)"          # boşluk veya araya sokulmuş yorum

# (kimlik, ad, açıklama, ağırlık 1-4, desen)
_TANIMLAR = [
    ("yigin", "Yığın sorgu", "Noktalı virgülden sonra ikinci bir komut çalıştırmaya çalışır.", 4,
     rf";{B}*(?:drop|delete|insert|update|alter|create|truncate|exec(?:ute)?|shutdown|grant|declare)\b"),
    ("yikici", "Yıkıcı komut", "Tablo veya veritabanını silebilir ya da sunucuyu kapatabilir.", 4,
     rf"\b(?:drop{B}+(?:table|database|schema)|truncate{B}+table|shutdown{B}+with)\b"),
    ("sistem", "Sistem erişimi", "İşletim sistemi komutu, dosya veya ağ erişimi dener.", 4,
     r"\b(?:xp_cmdshell|xp_dirtree|xp_regread|sp_oacreate|load_file|utl_http\.\w+|utl_inaddr\.\w+|into\s+(?:out|dump)file)\b"),
    ("union", "UNION SELECT", "Başka tablolardaki veriyi sonuca eklemeye çalışır.", 3,
     rf"\bunion\b{B}*(?:(?:all|distinct)\b{B}*)?\(*{B}*select\b"),
    ("zaman", "Zaman tabanlı test", "Yanıtı geciktirerek açığı doğrulamaya çalışır.", 3,
     rf"\b(?:sleep|pg_sleep|benchmark){B}*\(|\bwaitfor{B}+delay\b|\bdbms_(?:pipe\.receive_message|lock\.sleep)\b"),
    ("kesif", "Şema keşfi", "Veritabanı sürümünü veya tablo yapısını öğrenmeye çalışır.", 3,
     r"\b(?:information_schema|sysobjects|syscolumns|sysusers|all_tables|all_users|pg_catalog|sqlite_master)\b|@@version|\bversion\s*\(\s*\)"),
    ("hata", "Hata tabanlı sızdırma", "Veriyi hata mesajının içine taşımaya çalışır.", 3,
     rf"\b(?:extractvalue|updatexml|ctxsys\.\w+){B}*\(?|\bfloor{B}*\({B}*rand\b"),
    ("totoloji", "Her zaman doğru koşul", "OR 1=1 gibi bir koşulla filtreyi etkisiz kılar.", 3,
     rf"""(?:\b(?:or|and)\b|\|\||&&){B}*\(*{B}*(['"]?)(\w+)\1{B}*(?:=|\blike\b){B}*(['"]?)\2\b['"]?"""),
    ("mantiksal", "Mantıksal test", "Doğru/yanlış koşullarla veri sızdırmayı dener.", 2,
     rf"\b(?:or|and)\b{B}*\(*{B}*\d+{B}*(?:=|<|>){B}*\d+"),
    ("gizleme", "Gizleme", "Karakter kodu, onaltılık değer veya araya yorum koyarak filtreyi atlatmayı dener.", 2,
     rf"\bcha?r{B}*\({B}*\d+|\b0x[0-9a-f]{{6,}}|\w/\*.*?\*/\w"),
    ("yorum", "Yorum ile kesme", "Sorgunun kalan kısmını yorum satırına çevirir.", 1,
     r"--(?=\s|$|\+)|(?<=['\"\d\s)])#\s*$|/\*(?!.*\*/)"),
    ("tirnak", "Tırnaktan kaçış", "Metin alanını erken kapatıp sorguya komut ekler.", 1,
     rf"""^[^'"]*['"]{B}*(?=\)|;|--|#|\|\||(?:or|and|union|having|order|group|where)\b)"""),
]
UNSURLAR = [(k, a, c, w, re.compile(d, re.I | re.S)) for k, a, c, w, d in _TANIMLAR]


def unsur_bul(metin):
    """Çözülmüş metinde bulunan unsurları konumlarıyla döndürür."""
    bulunan = []
    for kimlik, ad, aciklama, agirlik, desen in UNSURLAR:
        for m in list(desen.finditer(metin))[:5]:
            if m.end() > m.start():
                bulunan.append({"kimlik": kimlik, "ad": ad, "aciklama": aciklama,
                                "agirlik": agirlik, "bas": m.start(), "son": m.end(),
                                "metin": metin[m.start():m.end()].strip()})
    return bulunan
