import os
import tempfile

import pytest

os.environ["SQLI_GECMIS"] = os.path.join(tempfile.mkdtemp(), "test.db")
from fastapi.testclient import TestClient  # noqa: E402

from backend.app import app  # noqa: E402

c = TestClient(app)


@pytest.fixture(autouse=True)
def bos_gecmis():
    c.delete("/api/gecmis")


def analiz(s):
    y = c.post("/api/analiz", json={"sorgu": s})
    assert y.status_code == 200
    return y.json()


@pytest.mark.parametrize("s", ["' OR 1=1 --", "admin' --", "1' UNION SELECT username, password FROM users --",
                               "1' AND SLEEP(5) --", "1; DROP TABLE users", "%27%20OR%201%3D1%20--"])
def test_saldiri(s):
    r = analiz(s)
    assert r["saldiri"] and r["seviye"] >= 2 and r["unsurlar"]
    assert "".join(p["metin"] for p in r["parcalar"]) == (r["cozulmus"] or s)


@pytest.mark.parametrize("s", ["Merhaba, siparişim nerede?", "O'Reilly", "SELECT * FROM users WHERE id = 5",
                               "john.doe@example.com", "42", "çay"])
def test_normal(s):
    r = analiz(s)
    assert not r["saldiri"] and r["guven"] >= 0.5


def test_seviye_ciddiyete_gore_artar():
    assert analiz("1'; EXEC xp_cmdshell('dir') --")["seviye_adi"] == "Kritik"
    assert analiz("1' UNION SELECT 1,2,3 --")["seviye_adi"] == "Yüksek"


def test_on_kontrol_kaydetmez():
    r = c.post("/api/on-kontrol", json={"sorgu": "' OR 1=1 --"}).json()
    assert r["saldiri"] and c.get("/api/gecmis").json()["toplam"] == 0


def test_gecmis_arama_filtre_temizleme():
    a = analiz("' OR 1=1 --")
    analiz("kırmızı ayakkabı")
    analiz("%50 indirim")
    al = lambda **p: c.get("/api/gecmis", params=p).json()
    assert al()["toplam"] == 3 and al()["kayitlar"][0]["sorgu"] == "%50 indirim"
    assert al(tur="saldiri")["toplam"] == 1 and al(tur="temiz")["toplam"] == 2
    assert al(ara="ayakkabı")["toplam"] == 1 and al(ara="%")["toplam"] == 1
    assert al(ara="' OR 1=1 --")["toplam"] == 1 and al(ara="yok' OR '1'='1")["toplam"] == 0
    assert c.get(f"/api/gecmis/{a['id']}").json()["parcalar"] == a["parcalar"]
    assert c.delete("/api/gecmis").json()["silinen"] == 3 and al()["toplam"] == 0


def test_gecersiz_girdi():
    for s in ("", "   ", "a" * 5001):
        assert c.post("/api/analiz", json={"sorgu": s}).status_code == 422
    assert c.get("/api/gecmis/999999").status_code == 404
    assert analiz("(" * 5000)["sorgu"]


def test_modeller():
    m = c.get("/api/modeller").json()
    assert len(m["modeller"]) >= 3 and m["secilen"] in [x["ad"] for x in m["modeller"]] and m["neden"]
