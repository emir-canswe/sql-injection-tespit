"""Analiz geçmişi (SQLite). Bütün sorgular parametrelidir."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


class Gecmis:
    def __init__(self, yol):
        self.yol = str(yol)
        with closing(self._baglan()) as b, b:
            b.execute("""CREATE TABLE IF NOT EXISTS analiz (
                id INTEGER PRIMARY KEY AUTOINCREMENT, zaman TEXT NOT NULL, sorgu TEXT NOT NULL,
                saldiri INTEGER NOT NULL, olasilik REAL NOT NULL, seviye INTEGER NOT NULL, sonuc TEXT NOT NULL)""")

    def _baglan(self):
        b = sqlite3.connect(self.yol, timeout=5)
        b.row_factory = sqlite3.Row
        return b

    def ekle(self, sonuc):
        zaman = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with closing(self._baglan()) as b, b:
            c = b.execute("INSERT INTO analiz (zaman, sorgu, saldiri, olasilik, seviye, sonuc) VALUES (?,?,?,?,?,?)",
                          (zaman, sonuc["sorgu"], int(sonuc["saldiri"]), sonuc["olasilik"], sonuc["seviye"],
                           json.dumps(sonuc, ensure_ascii=False)))
            return c.lastrowid, zaman

    def listele(self, ara="", tur="hepsi", limit=50, atla=0):
        kosul, deger = ["1=1"], []
        if ara:
            kacis = ara.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            kosul.append("sorgu LIKE ? ESCAPE '\\'")
            deger.append(f"%{kacis}%")
        if tur != "hepsi":
            kosul.append("saldiri = ?")
            deger.append(int(tur == "saldiri"))
        nerede = " AND ".join(kosul)            # yalnızca yukarıdaki sabit metinlerden oluşur
        with closing(self._baglan()) as b:
            toplam = b.execute(f"SELECT COUNT(*) FROM analiz WHERE {nerede}", deger).fetchone()[0]
            satirlar = b.execute(f"SELECT id, zaman, sorgu, saldiri, olasilik, seviye FROM analiz WHERE {nerede} "
                                 "ORDER BY id DESC LIMIT ? OFFSET ?", [*deger, limit, atla]).fetchall()
            genel = b.execute("SELECT COUNT(*), COALESCE(SUM(saldiri), 0) FROM analiz").fetchone()
        return {"toplam": toplam, "genel": {"hepsi": genel[0], "saldiri": genel[1], "temiz": genel[0] - genel[1]},
                "kayitlar": [dict(s) | {"saldiri": bool(s["saldiri"])} for s in satirlar]}

    def getir(self, kayit_id):
        with closing(self._baglan()) as b:
            s = b.execute("SELECT id, zaman, sonuc FROM analiz WHERE id = ?", (kayit_id,)).fetchone()
        return json.loads(s["sonuc"]) | {"id": s["id"], "zaman": s["zaman"]} if s else None

    def temizle(self):
        with closing(self._baglan()) as b, b:
            return b.execute("DELETE FROM analiz").rowcount
