# Makine Öğrenmesiyle SQL Injection Tespiti

Bir web formuna yazılan metnin SQL Injection içerip içermediğini tahmin eden makine öğrenmesi modeli, FastAPI servisi ve dört ekranlı web arayüzü.

YZL351 Final Ödevi, Proje 8 · Emircan Can · 02230224070

![Analiz sonuç ekranı](rapor/gorseller/ekran2_sonuc.png)

## Kurulum

Gereken: Python 3.12 veya üstü (3.12 ile test edildi).

**Windows:** `baslat.bat` dosyasına çift tıkla. İlk açılışta paketler kurulur, sonra tarayıcıda http://127.0.0.1:8000 açılır.

**Elle:**

```bash
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn backend.app:app --port 8000
```

Eğitilmiş model repoda hazırdır, yeniden eğitmek gerekmez.

## Ekranlar

1. **Girdi Analiz:** Yazarken anlık kontrol; tehlikede kırmızı çerçeve, titreşim ve alarm ikonu.
2. **Analiz Sonuç:** Karar, modelin güveni, tehlike seviyesi, şüpheli unsurlar.
3. **Model Performans:** Beş modelin tablo ve grafiklerle karşılaştırması, seçilme nedeni.
4. **Analiz Geçmişi:** Arama, sonuç türüne göre filtre, tamamen temizleme.

## API

| Yöntem | Adres | Görev |
|---|---|---|
| POST | `/api/analiz` | Tam analiz, geçmişe kaydeder. Gövde: `{"sorgu": "..."}` |
| POST | `/api/on-kontrol` | Yazarken hafif kontrol, kaydetmez |
| GET | `/api/gecmis?ara=&tur=hepsi\|saldiri\|temiz` | Geçmişi listeler |
| GET | `/api/gecmis/{id}` | Tek kaydın ayrıntısı |
| DELETE | `/api/gecmis` | Geçmişi temizler |
| GET | `/api/modeller` | Tüm modellerin metrikleri |

Etkileşimli belge: http://127.0.0.1:8000/docs (bu sayfa internet bağlantısı ister).

## Klasörler

```
notebooks/   01_veri_analizi.ipynb, 02_model_gelistirme.ipynb
sqli/        metin işleme, özellikler, eğitim, tahmin
backend/     FastAPI servisi ve SQLite geçmişi
frontend/    HTML, CSS, JavaScript arayüz
modeller/    kaydedilmiş model ve metrikler
veri/        veri seti ve kaynak bilgisi
tests/       API testleri
rapor/       PDF rapor ve görseller
```

## Yeniden eğitme ve test

```bash
pip install -r requirements-gelistirme.txt
python -m pytest tests
```

Modeli yeniden eğitmek için `notebooks/02_model_gelistirme.ipynb` baştan sona çalıştırılır.

## Sınırlar

- Araç eğitim amaçlıdır. Gerçek uygulamada asıl önlem parametreli sorgudur.
- `SELECT * FROM users` gibi tam SQL cümleleri veri setinde normal sayıldığı için model de normal der.
- Model yanılabilir. Model "temiz" dediği halde güçlü bir saldırı kalıbı varsa arayüz "incelenmeli" uyarısı verir.
