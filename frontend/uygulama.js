"use strict";
// Kullanıcı metni sayfaya yalnızca textContent ile yazılır; innerHTML kullanılmaz.
const $ = (s) => document.querySelector(s);
const SVG = "http://www.w3.org/2000/svg";
const SEVIYE = ["Güvenli", "Düşük", "Orta", "Yüksek", "Kritik"];

function el(ad, ozellik = {}, ...cocuk) {
  const e = document.createElement(ad);
  for (const [k, d] of Object.entries(ozellik)) k in e && k !== "list" ? (e[k] = d) : e.setAttribute(k, d);
  e.append(...cocuk.flat().filter((x) => x !== null && x !== undefined));
  return e;
}
function svg(ad, ozellik = {}, ...cocuk) {
  const e = document.createElementNS(SVG, ad);
  for (const [k, d] of Object.entries(ozellik)) e.setAttribute(k, d);
  e.append(...cocuk);
  return e;
}
const yuzde = (x) => x > .999 ? "%99,9+" : x < .001 ? "%0,1'den az" : "%" + (x * 100).toLocaleString("tr-TR", { maximumFractionDigits: 1 });
const sayi = (x, n = 4) => x.toLocaleString("tr-TR", { minimumFractionDigits: n, maximumFractionDigits: n });

function ikon(tur) {
  const renk = { iyi: "#0aac23", uyari: "#fbb315", tehlikede: "#dc3c3d", bekle: "#8a8d93" }[tur];
  const ic = tur === "bekle" ? "#fff" : tur === "uyari" ? "#0b0b0b" : "#fff";
  const s = svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" });
  if (tur === "iyi" || tur === "bekle") {
    s.append(svg("circle", { cx: 12, cy: 12, r: 11, fill: renk }),
      svg("path", { d: tur === "iyi" ? "M7 12.5l3.4 3.4L17 9" : "M7.5 12h9", fill: "none", stroke: ic, "stroke-width": 2.2, "stroke-linecap": "round", "stroke-linejoin": "round" }));
  } else {
    s.append(svg("path", { d: "M12 1.8 23.2 21.4H.8z", fill: renk, stroke: renk, "stroke-width": 1.2, "stroke-linejoin": "round" }),
      svg("path", { d: "M12 8.5v6M12 17.8v.1", stroke: ic, "stroke-width": 2.2, "stroke-linecap": "round" }));
  }
  return s;
}
const gorunum = (r) => (r.saldiri ? "tehlikede" : r.seviye > 0 ? "uyari" : "iyi");

async function api(yol, secenek = {}) {
  let y;
  try {
    y = await fetch("/api/" + yol, secenek.govde ? { ...secenek, method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(secenek.govde) } : secenek);
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new Error("Sunucuya ulaşılamadı. Servisin çalıştığından emin ol.");
  }
  const veri = await y.json().catch(() => ({}));
  if (!y.ok) throw new Error(veri.detail || "Beklenmeyen bir hata oluştu.");
  return veri;
}

/* ---------- Ekran geçişi ---------- */
const EKRANLAR = { girdi: () => $("#sorgu").focus(), sonuc: () => {}, modeller: modelleriGoster, gecmis: () => gecmisiYukle(true) };
function gec() {
  const [ad, id] = location.hash.slice(1).split("/");
  const ekran = EKRANLAR[ad] ? ad : "girdi";
  for (const k of Object.keys(EKRANLAR)) $("#ekran-" + k).hidden = k !== ekran;
  document.querySelectorAll("nav a").forEach((a) => a.getAttribute("href") === "#" + ekran ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  if (ekran === "sonuc" && id && String(acikSonuc?.id) !== id) kayitAc(id);
  EKRANLAR[ekran]();
}

/* ---------- 4.1 Girdi Analiz ---------- */
const ORNEKLER = ["' OR 1=1 --", "1' UNION SELECT username, password FROM users --", "1; DROP TABLE users", "1' AND SLEEP(5) --",
  "%27%20OR%201%3D1%20--", "İstanbul'da en iyi restoranlar", "O'Reilly", "SELECT name FROM products WHERE price < 100"];
let zamanlayici, istekIptal, sonTehlike = false;

function durumYaz(tur, baslik, metin) {
  const k = $("#kutu");
  k.classList.remove("iyi", "uyari", "tehlikede");
  if (tur !== "bekle") k.classList.add(tur);
  $("#durum-ikon").replaceChildren(ikon(tur));
  $("#durum-baslik").textContent = baslik;
  $("#durum-metin").textContent = metin;
  const tehlike = tur === "tehlikede";
  if (tehlike && !sonTehlike) {
    k.classList.remove("titre");
    void k.offsetWidth;
    k.classList.add("titre");
    navigator.vibrate?.(150);
  }
  sonTehlike = tehlike;
}
function girdiDegisti() {
  const s = $("#sorgu").value;
  $("#sayac").textContent = `${s.length} / 5000`;
  $("#analiz-dugme").disabled = !s.trim();
  $("#form-hata").textContent = "";
  clearTimeout(zamanlayici);
  istekIptal?.abort();
  if (!s.trim()) return durumYaz("bekle", "Yazmaya başla", "Anlık değerlendirme burada görünür.");
  zamanlayici = setTimeout(async () => {
    istekIptal = new AbortController();
    try {
      const r = await api("on-kontrol", { govde: { sorgu: s }, signal: istekIptal.signal });
      const unsur = r.unsurlar.length ? " Şüpheli: " + r.unsurlar.join(", ") + "." : "";
      if (r.saldiri) durumYaz("tehlikede", `Tehlikeli girdi: ${r.seviye_adi}`, `Saldırı olasılığı ${yuzde(r.olasilik)}.${unsur}`);
      else if (r.seviye) durumYaz("uyari", "Dikkat: incelenmeli", `Saldırı olasılığı ${yuzde(r.olasilik)}.${unsur}`);
      else durumYaz("iyi", "Güvenli görünüyor", `Saldırı olasılığı ${yuzde(r.olasilik)}.`);
    } catch (e) {
      if (e.name !== "AbortError") durumYaz("bekle", "Anlık kontrol yapılamadı", e.message);
    }
  }, 200);
}
async function tamAnaliz(olay) {
  olay.preventDefault();
  const d = $("#analiz-dugme");
  if (d.disabled) return;
  d.disabled = true;
  d.textContent = "Analiz ediliyor…";
  try {
    const r = await api("analiz", { govde: { sorgu: $("#sorgu").value } });
    sonucGoster(r);
    location.hash = "sonuc/" + r.id;
  } catch (e) {
    $("#form-hata").textContent = e.message;
  } finally {
    d.disabled = !$("#sorgu").value.trim();
    d.textContent = "Tam analizi başlat";
  }
}

/* ---------- 4.2 Analiz Sonuç ---------- */
let acikSonuc = null;
async function kayitAc(id) {
  try { sonucGoster(await api("gecmis/" + encodeURIComponent(id))); }
  catch (e) { acikSonuc = null; $("#sonuc-icerik").hidden = true; $("#sonuc-bos").hidden = false; $("#sonuc-bos p").textContent = e.message; }
}
function sonucGoster(r) {
  acikSonuc = r;
  const tur = gorunum(r);
  const baslik = r.saldiri ? "Saldırı tespit edildi" : r.incelenmeli ? "Saldırı bulunmadı, incelenmeli" : "Saldırı bulunmadı";
  const metin = r.saldiri ? "Bu girdi SQL Injection olarak sınıflandırıldı."
    : r.incelenmeli ? "Model normal buldu, ancak girdide dikkat edilmesi gereken bir kalıp var veya olasılık sınıra yakın."
    : "Bu girdi normal olarak sınıflandırıldı.";
  const parcalar = r.parcalar.map((p) => {
    const e = p.etki >= .6 ? "e3" : p.etki >= .25 ? "e2" : p.etki >= .08 ? "e1" : "";
    if (!e && !p.kalip) return p.metin;
    return el("mark", { className: `${e} ${p.kalip ? "kalip" : ""}`.trim(), title: e ? `Modele göreli etkisi: ${yuzde(p.etki)}` : "Bilinen saldırı kalıbı" }, p.metin);
  });
  const dolgu = el("i"); dolgu.style.width = r.guven * 100 + "%";
  $("#sonuc-icerik").replaceChildren(
    el("div", { className: "kart karar " + tur }, ikon(tur), el("div", {}, el("h2", {}, baslik), el("p", {}, metin))),
    el("div", { className: "ikili" },
      el("div", { className: "kart" }, el("h2", {}, "Modelin güveni"), el("div", { className: "buyuk" }, yuzde(r.guven)), el("div", { className: "cubuk" }, dolgu),
        el("p", { className: "kucuk" }, `Saldırı olasılığı ${yuzde(r.olasilik)} · ${r.model} · ${sayi(r.sure_ms, 1)} ms`)),
      el("div", { className: "kart" }, el("h2", {}, "Tehlike seviyesi"), el("div", { className: "buyuk" }, r.seviye_adi),
        el("div", { className: "olcek" }, SEVIYE.map((_, i) => el("i", { className: i <= r.seviye ? "d" + r.seviye : "" })), SEVIYE.map((s, i) => el("span", { className: i === r.seviye ? "secili" : "" }, s))))),
    el("div", { className: "kart" }, el("h2", {}, r.cozulmus ? "Sorgu (kodlaması çözülmüş)" : "Sorgu"), el("pre", { className: "kod" }, parcalar),
      r.saldiri || r.unsurlar.length ? el("div", { className: "aciklama" },
        r.saldiri ? el("span", {}, el("mark", {}, "Dolgu"), " modelin kararını en çok etkileyen parçalar") : null,
        r.unsurlar.length ? el("span", {}, el("u", {}, "Altı çizili"), " bilinen saldırı kalıbı") : null) : null,
      r.cozulmus ? el("p", { className: "kucuk" }, "Gönderilen hali: ", r.sorgu) : null),
    el("div", { className: "kart" }, el("h2", {}, "Şüpheli unsurlar"),
      r.unsurlar.length ? el("ul", { className: "unsurlar" }, r.unsurlar.map((u) => el("li", {}, el("b", {}, u.ad), el("p", {}, u.aciklama), u.ornekler.map((o) => el("code", {}, o)))))
        : el("p", { className: "alt" }, r.saldiri ? "Bilinen bir kalıpla eşleşmedi. Model kararını sorguda dolguyla işaretlenen parçalara göre verdi." : "Şüpheli unsur bulunmadı.")),
    el("p", {}, el("a", { className: "dugme", href: "#girdi" }, "Yeni sorgu")));
  $("#sonuc-bos").hidden = true;
  $("#sonuc-icerik").hidden = false;
}

/* ---------- 4.3 Model Performans ---------- */
let modellerHazir = false;
function ipucuBagla(kap, hedef, metin) {
  const goster = () => {
    kap.querySelector(".ipucu")?.remove();
    const k = kap.getBoundingClientRect(), h = hedef.getBoundingClientRect(), i = el("div", { className: "ipucu" }, metin);
    kap.append(i);
    const yari = i.offsetWidth / 2;
    i.style.left = Math.min(Math.max(h.left + h.width / 2 - k.left, yari), k.width - yari) + "px";
    i.style.top = h.top - k.top + "px";
  };
  const gizle = () => kap.querySelector(".ipucu")?.remove();
  hedef.setAttribute("tabindex", "0"); hedef.setAttribute("role", "img"); hedef.setAttribute("aria-label", metin);
  hedef.addEventListener("pointerenter", goster); hedef.addEventListener("pointerleave", gizle);
  hedef.addEventListener("focus", goster); hedef.addEventListener("blur", gizle);
}
const G = { w: 860, sol: 160, sag: 50 };
function f2Grafik(m) {
  const alt = Math.floor(Math.min(...m.map((x) => x.cv_f2 - x.cv_f2_std)) * 500) / 500, ust = Math.ceil(Math.max(...m.map((x) => x.cv_f2 + x.cv_f2_std)) * 500) / 500;
  const x = (d) => G.sol + (d - alt) / (ust - alt) * (G.w - G.sol - G.sag), h = m.length * 40 + 34, kap = el("div", { className: "grafik" }), s = svg("svg", { viewBox: `0 0 ${G.w} ${h}` });
  for (let i = 0, n = Math.round((ust - alt) / .002); i <= n; i++) {
    const d = alt + i * .002;
    s.append(svg("line", { x1: x(d), x2: x(d), y1: 0, y2: h - 28, stroke: "var(--izgara)" }), svg("text", { x: x(d), y: h - 8, "text-anchor": "middle" }, sayi(d, 3)));
  }
  kap.append(s);
  m.forEach((k, i) => {
    const y = i * 40 + 20;
    const g = svg("g", {}, svg("rect", { x: G.sol, y: y - 18, width: G.w - G.sol - G.sag, height: 36, fill: "transparent" }),
      svg("line", { x1: x(k.cv_f2 - k.cv_f2_std), x2: x(k.cv_f2 + k.cv_f2_std), y1: y, y2: y, stroke: "var(--s1)", "stroke-width": 2, "stroke-linecap": "round" }),
      svg("circle", { cx: x(k.cv_f2), cy: y, r: 6, class: "r1", stroke: "var(--yuzey)", "stroke-width": 2 }));
    s.append(svg("text", { x: G.sol - 12, y: y + 5, "text-anchor": "end", class: "ad" }, k.ad), g);
    ipucuBagla(kap, g, `${k.ad}: F2 ${sayi(k.cv_f2)} ± ${sayi(k.cv_f2_std)}`);
  });
  return kap;
}
function hataGrafik(m) {
  const enb = Math.ceil(Math.max(...m.flatMap((k) => [k.test.fp, k.test.fn])) / 5) * 5, x = (d) => G.sol + d / enb * (G.w - G.sol - G.sag);
  const h = m.length * 48 + 30, kap = el("div", { className: "grafik" }), s = svg("svg", { viewBox: `0 0 ${G.w} ${h}` });
  for (let d = 0; d <= enb; d += 5) s.append(svg("line", { x1: x(d), x2: x(d), y1: 0, y2: h - 26, stroke: d ? "var(--izgara)" : "var(--ikincil)" }), svg("text", { x: x(d), y: h - 6, "text-anchor": "middle" }, String(d)));
  kap.append(el("div", { className: "lejant" }, el("span", {}, el("i", { className: "r1" }), "Yanlış alarm"), el("span", {}, el("i", { className: "r2" }), "Kaçan saldırı")), s);
  m.forEach((k, i) => {
    s.append(svg("text", { x: G.sol - 12, y: i * 48 + 27, "text-anchor": "end", class: "ad" }, k.ad));
    [["r1", k.test.fp, "yanlış alarm"], ["r2", k.test.fn, "kaçan saldırı"]].forEach(([r, d, ad], j) => {
      const y = i * 48 + 5 + j * 18, w = x(d) - G.sol, u = Math.min(4, w);
      const g = svg("g", {}, svg("rect", { x: G.sol, y, width: Math.max(w, 24), height: 16, fill: "transparent" }),
        svg("path", { d: `M${G.sol} ${y}h${w - u}q${u} 0 ${u} ${u}v${16 - 2 * u}q0 ${u} ${-u} ${u}h${u - w}z`, class: r }));
      s.append(g, svg("text", { x: x(d) + 7, y: y + 13, class: "deger" }, String(d)));
      ipucuBagla(kap, g, `${k.ad}: ${d} ${ad}`);
    });
  });
  return kap;
}
async function modelleriGoster() {
  if (modellerHazir) return;
  try {
    const v = await api("modeller"), m = v.modeller, bas = ["Algoritma", "F2 (çapraz doğr.)", "Doğruluk", "Kesinlik", "Duyarlılık", "F1", "F2", "ROC AUC", "Yanlış alarm oranı", "Gel. örn. hata", "Süre"];
    $("#modeller-icerik").replaceChildren(
      el("div", { className: "kart" }, el("p", { className: "kucuk" }, "En iyi model"), el("div", { className: "buyuk" }, v.secilen), el("p", {}, el("b", {}, "Neden seçildi? "), v.neden)),
      el("div", { className: "kart" }, el("h2", {}, "Çapraz doğrulama F2 değeri"), el("p", { className: "alt" }, "Nokta 5 katın ortalaması, çizgi ±1 standart sapma. Çizgilerin örtüşmesi modellerin birbirine çok yakın olduğunu gösterir. Eksen 0'dan başlamaz."), f2Grafik(m)),
      el("div", { className: "kart" }, el("h2", {}, "Test setindeki hatalar"), el("p", { className: "alt" }, `${v.test_satiri.toLocaleString("tr-TR")} sorguda yapılan hata sayısı.`), hataGrafik(m)),
      el("div", { className: "kart" }, el("h2", {}, "Tüm metrikler"), el("div", { className: "tablo", tabIndex: 0 }, el("table", {}, el("thead", {}, el("tr", {}, bas.map((b) => el("th", { scope: "col" }, b)))),
        el("tbody", {}, m.map((k) => el("tr", { className: k.ad === v.secilen ? "secilen" : "" },
          el("td", {}, k.ad, k.ad === v.secilen ? el("span", { className: "rozet" }, "Seçilen") : null),
          [sayi(k.cv_f2), sayi(k.test.dogruluk), sayi(k.test.kesinlik), sayi(k.test.duyarlilik), sayi(k.test.f1), sayi(k.test.f2), sayi(k.test.roc_auc), "%" + sayi(k.test.yanlis_alarm_orani * 100, 2), `${k.zorlu.fp + k.zorlu.fn} / 60`, sayi(k.sure_ms, 1) + " ms"].map((d) => el("td", {}, d))))))),
        el("p", { className: "kucuk" }, "İlk sütun ve geliştirme örnekleri model seçiminde kullanıldı. Diğerleri modelin eğitimde hiç görmediği test setinden. F2, kaçan saldırıya yanlış alarmdan daha çok ağırlık verir.")));
    modellerHazir = true;
  } catch (e) { $("#modeller-icerik").replaceChildren(el("p", { className: "hata" }, e.message)); }
}

/* ---------- 4.4 Analiz Geçmişi ---------- */
let tur = "hepsi", yuklenen = 0, gecmisSira = 0, kayitSayisi = 0;
async function gecmisiYukle(bastan) {
  const sira = ++gecmisSira;
  if (bastan) yuklenen = 0;
  const liste = $("#gecmis-liste");
  try {
    const v = await api("gecmis?" + new URLSearchParams({ ara: $("#ara").value.trim(), tur, limit: 50, atla: yuklenen }));
    if (sira !== gecmisSira) return;
    kayitSayisi = v.genel.hepsi;
    document.querySelectorAll(".secim button").forEach((b) => { b.textContent = `${{ hepsi: "Hepsi", saldiri: "Saldırı", temiz: "Temiz" }[b.dataset.tur]} (${v.genel[b.dataset.tur]})`; });
    $("#temizle").disabled = !v.genel.hepsi;
    const satirlar = v.kayitlar.map((k) => {
      const b = el("button", { className: "kayit", type: "button" }, ikon(gorunum(k)), el("code", {}, k.sorgu.replace(/\s+/g, " ").slice(0, 200)),
        el("small", {}, `${k.saldiri ? "Saldırı" : "Temiz"} · ${SEVIYE[k.seviye]} · ${yuzde(k.saldiri ? k.olasilik : 1 - k.olasilik)} güven · ${new Date(k.zaman).toLocaleString("tr-TR", { dateStyle: "short", timeStyle: "short" })}`));
      b.addEventListener("click", () => { location.hash = "sonuc/" + k.id; });
      return b;
    });
    if (bastan) liste.replaceChildren();
    liste.append(...satirlar);
    yuklenen += satirlar.length;
    if (!yuklenen) liste.replaceChildren(el("div", { className: "bos" }, el("p", {}, v.genel.hepsi ? "Aramana uyan kayıt yok." : "Henüz analiz yapılmadı."), v.genel.hepsi ? null : el("a", { className: "dugme", href: "#girdi" }, "Sorgu gir")));
    $("#daha").hidden = yuklenen >= v.toplam;
  } catch (e) { if (sira === gecmisSira) { liste.replaceChildren(el("p", { className: "hata" }, e.message)); $("#daha").hidden = true; } }
}

/* ---------- Başlangıç ---------- */
$("#sorgu").addEventListener("input", girdiDegisti);
$("#sorgu").addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("#form").requestSubmit(); });
$("#form").addEventListener("submit", tamAnaliz);
$("#ornekler").append(...ORNEKLER.map((o) => { const b = el("button", { type: "button" }, o); b.addEventListener("click", () => { $("#sorgu").value = o; sonTehlike = false; girdiDegisti(); $("#sorgu").focus(); }); return b; }));
let araZaman;
$("#ara").addEventListener("input", () => { clearTimeout(araZaman); araZaman = setTimeout(() => gecmisiYukle(true), 200); });
document.querySelectorAll(".secim button").forEach((b) => b.addEventListener("click", () => {
  tur = b.dataset.tur;
  document.querySelectorAll(".secim button").forEach((x) => x.setAttribute("aria-pressed", x === b));
  gecmisiYukle(true);
}));
$("#daha").addEventListener("click", () => gecmisiYukle(false));
$("#temizle").addEventListener("click", () => { $("#onay-metin").textContent = `${kayitSayisi} kaydın tamamı kalıcı olarak silinecek.`; $("#onay").returnValue = ""; $("#onay").showModal(); });
$("#onay").addEventListener("close", async () => {
  if ($("#onay").returnValue !== "evet") return;
  try { await api("gecmis", { method: "DELETE" }); acikSonuc = null; $("#sonuc-icerik").hidden = true; $("#sonuc-bos").hidden = false; $("#ara").value = ""; } catch { /* liste yenilenince hata görünür */ }
  gecmisiYukle(true);
});
window.addEventListener("hashchange", gec);
girdiDegisti();
gec();
