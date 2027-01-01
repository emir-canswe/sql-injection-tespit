"""Veri setinde eksik kalan iki grubu tamamlayan üretilmiş eğitim örnekleri.

Veri analizi iki boşluk gösterdi: (1) yığın sorgu saldırıları çok az, (2) normal
sınıfta günlük cümle neredeyse yok. Buradaki örnekler YALNIZCA eğitimde kullanılır,
hiçbir ölçüme (test, çapraz doğrulama) katılmaz.
"""
import random

import pandas as pd

_TABLO = ["users", "accounts", "customers", "products", "orders", "members", "employees", "kullanicilar",
          "siparisler", "payments", "messages", "settings"]
_KOLON = ["name", "email", "status", "role", "price", "password", "balance", "active"]
_ON = ["{n}", "{n}'", "{w}'", "'", "{n})", "{w}')", '{n}"', '"', "{n}'))"]
_KOMUT = ["drop table {t}", "drop database {t}", "delete from {t}", "delete from {t} where id={n}",
          "update {t} set {k}='{w}'", "update {t} set {k}={n} where id={n}", "truncate table {t}",
          "insert into {t} values ({n},'{w}')", "insert into {t} ({k}) values ('{w}')",
          "alter table {t} drop column {k}", "create table {w} (id int)", "exec xp_cmdshell '{w}'",
          "exec master..xp_cmdshell('{w}')", "shutdown", "select {k} from {t}"]
_SON = ["", "", ";", "--", " --", "; --", ";#"]

_KISI = ["Ali", "Zeynep", "Mehmet", "Elif", "Can", "Deniz", "Burak", "Ankara", "İzmir", "Bursa", "Trabzon",
         "Sarah", "Tom", "Emma", "Lucas", "Paris", "London"]
_EK = ["'nin", "'in", "'da", "'dan", "'a", "'ya", "'s", "'s"]
_SOYAD = ["O'Connor", "O'Hara", "D'Souza", "L'Oréal", "O'Neill", "N'Diaye", "D'Arcy"]
_NESNE = ["telefon", "kitap", "ayakkabı", "bilgisayar", "sipariş", "çanta", "phone", "jacket", "laptop",
          "ticket", "coffee", "camera"]
_CUMLE = [
    "{p}{e} {o} fiyatı ne kadar?", "{p}{e} yeni {o} modeli", "{s} and {p}", "{s} & Co.", "Mr. {s}",
    "{o} arıyorum, {n} TL altı olsun", "{o} için indirim var mı?", "{o} (kırmızı) {n} adet",
    "merhaba {p}, {o} hazır mı?", "{p} ile {p2} arasında kaç km var?", "{o}: {n},{n} TL",
    "I'd like to return my {o}", "don't forget the {o}!", "can't find my {o}", "{p} or {p2}?",
    "{o} and {o2} set", "red or blue {o}", "please select your {o}", "update on my {o} order",
    "where is my {o}?", "drop the {o} at the door", "create a new {o} list", "delete the {o} from my list",
    "insert the {o} here", "union of {o} and {o2}", "order by phone or online", "top {n} {o} deals -- save now",
    "{n}% indirim - {o}", "{n}+{n}={n}", "{n} x {n} = {n}", "a={n}; b={n}", "f(x) = {n}x + {n}",
    "{p}#{n}", "{w}@{n}!{p}", "C# {o} app", "#{o} #{o2}", "{p}!{n}#", "{p}_{n}$", "{o} & {o2}; {n} adet",
    "{p} said \"{o}\"", "'{o}' nedir?", "\"{o} {o2}\"", "https://site.com/{w}?id={n}&page={n}",
]


def uret(adet=700, tohum=7):
    r = random.Random(tohum)

    def doldur(kalip):
        while "{n}" in kalip:
            kalip = kalip.replace("{n}", str(r.randint(1, 9999)), 1)
        for ad, liste in {"{t}": _TABLO, "{k}": _KOLON, "{p2}": _KISI, "{p}": _KISI, "{e}": _EK, "{s}": _SOYAD,
                          "{o2}": _NESNE, "{o}": _NESNE}.items():
            while ad in kalip:
                kalip = kalip.replace(ad, r.choice(liste), 1)
        while "{w}" in kalip:
            kalip = kalip.replace("{w}", "".join(r.choices("abcdefghijklmnoprstuvyz", k=r.randint(3, 8))), 1)
        return kalip

    saldiri, normal = set(), set()
    while len(saldiri) < adet:
        s = doldur(r.choice(_ON) + r.choice([";", "; "]) + r.choice(_KOMUT) + r.choice(_SON))
        saldiri.add(s.upper() if r.random() < .3 else s)
    while len(normal) < adet:
        normal.add(doldur(r.choice(_CUMLE)))
    return pd.DataFrame([(s, 1) for s in sorted(saldiri)] + [(s, 0) for s in sorted(normal)],
                        columns=["sorgu", "etiket"])
