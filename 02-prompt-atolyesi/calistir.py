"""
Proje 2 - Prompt Mühendisliği Atölyesi

Aynı 10 haber başlığını 4 farklı promptla modele sınıflandırtır ve
her promptun kaç örnekte doğru cevap verdiğini ölçer.

Kullanım:
    python calistir.py            Ana test (temperature 0)  -> sonuclar.csv, detay.csv
    python calistir.py --tekrar   Promptları iki kez çalıştırıp cevapların
                                  değişip değişmediğine bakar -> tekrar_testi.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

# ----------------------------------------------------------------- Ayarlar

KLASOR = Path(__file__).resolve().parent
KOK = KLASOR.parent
VERI_DOSYASI = KLASOR / "veri" / "basliklar.csv"
PROMPT_KLASORU = KLASOR / "promptlar"
SONUC_DOSYASI = KLASOR / "sonuclar.csv"
DETAY_DOSYASI = KLASOR / "detay.csv"
TEKRAR_DOSYASI = KLASOR / "tekrar_testi.csv"
BULGULAR_DOSYASI = KLASOR / "bulgular.md"

KATEGORILER = ["Spor", "Ekonomi", "Teknoloji", "Sağlık"]
PROMPT_ADLARI = {
    "1_kisa": "Kısa",
    "2_ayrintili": "Ayrıntılı",
    "3_ornekli": "Örnekli (few-shot)",
    "4_formatli": "Formatlı",
}
ANA_TEST_SICAKLIGI = 0.0          # Ölçümde tutarlılık istiyoruz
TEKRAR_SICAKLIKLARI = (0.0, 1.0)  # Rastgeleliği görmek için iki uç değer
# Tekrar testinde iki prompt yeterli: biri serbest cevaplı, biri tek kelimelik.
# (Ücretsiz sürümün günlük istek sınırını da korur.)
TEKRAR_PROMPTLARI = ("Kısa", "Formatlı")
MAX_TOKENS = 1024

load_dotenv(KOK / ".env")
for _ad in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
    if os.environ.get(_ad) == "":
        del os.environ[_ad]  # .env'de boş bırakılmış satır hata vermesin
MODEL = os.environ.get("LLM_MODEL") or "gemini-3.5-flash-lite"
# Ücretsiz sürüm dakikada en fazla 15 istek kabul ediyor; istekler arasında bu kadar saniye beklenir.
ISTEK_ARALIGI = float(os.environ.get("ISTEK_ARALIGI_SN") or 4.5)

# ------------------------------------------------------- Terminal renkleri
# Üç renk: camgöbeği = başlık/bilgi, yeşil = doğru/başarılı, kırmızı = yanlış/hata

for _akis in (sys.stdout, sys.stderr):
    _akis.reconfigure(encoding="utf-8")


def _renk_acik_mi() -> bool:
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return False
    if os.name == "nt":
        os.system("")  # Windows konsolunda renk kodlarını etkinleştirir
    return True


_RENK = _renk_acik_mi()


def _boya(kod: str, metin: str) -> str:
    return f"\033[{kod}m{metin}\033[0m" if _RENK else metin


def baslik(m: str) -> str: return _boya("1;96", m)
def basari(m: str) -> str: return _boya("92", m)
def hata(m: str) -> str: return _boya("91", m)
def soluk(m: str) -> str: return _boya("2", m)


def cik(mesaj: str) -> None:
    print(hata("Hata: ") + mesaj, file=sys.stderr)
    sys.exit(1)

# ------------------------------------------------------- Metin yardımcıları

_SADELESTIR = str.maketrans("çğıöşüâ", "cgiosua")


def sade(metin: str) -> str:
    """Karşılaştırma için: Türkçe kurala göre küçük harf + noktasız/şapkasız harf."""
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    return metin.translate(_SADELESTIR)


def ilk_kategori(metin: str) -> str | None:
    """Metinde ilk geçen kategori adını döndürür. Hiçbiri yoksa None."""
    s = sade(metin)
    bulunanlar = [(s.find(sade(k)), k) for k in KATEGORILER if sade(k) in s]
    return min(bulunanlar)[1] if bulunanlar else None


# Modelin kararını açıkça söylediği kalıplar (sadeleştirilmiş metin üzerinde aranır):
#   "Kategori: Ekonomi", "doğru kategori: **Ekonomi**", "son karar: **Ekonomi**"
#   "**Ekonomi** kategorisine girer"   ("Spor kategorisiyle de ilgili" bir karar sayılmaz)
_KATEGORI_SADE = {sade(k): k for k in KATEGORILER}
_K = "|".join(_KATEGORI_SADE)
_KARAR = re.compile(rf"(?:kategori|karar)\w*\s*:[*_\s]*({_K})\b|\b({_K})[*_\s]*kategorisi(?:ne|nde)\b")
_KALIN = re.compile(rf"\*\*\s*({_K})\s*\*\*")


def kategoriyi_bul(metin: str) -> str | None:
    """Modelin cevabındaki kararı bulur.

    Uzun gerekçeli cevaplarda ilk geçen kategori her zaman karar değildir
    ("ilk akla gelen Spor olabilir, ama ... doğru kategori: **Sağlık**").
    Sıra: 1) açık karar kalıplarının sonuncusu (model fikrini değiştirirse son kararı sayılır),
    2) yoksa kalın yazılmış ilk kategori, 3) o da yoksa metinde ilk geçen kategori.
    """
    s = sade(metin)
    kararlar = [a or b for a, b in _KARAR.findall(s)]
    if kararlar:
        return _KATEGORI_SADE[kararlar[-1]]
    kalinlar = _KALIN.findall(s)
    if kalinlar:
        return _KATEGORI_SADE[kalinlar[0]]
    return ilk_kategori(metin)


def format_uygun_mu(cevap: str) -> bool:
    """Cevap yalnızca kategori adından mı oluşuyor? (Açıklama, ek kelime yok.)"""
    temiz = cevap.strip().strip(".!*\"'`").strip()
    return sade(temiz) in {sade(k) for k in KATEGORILER}


def tek_satir(metin: str) -> str:
    return " / ".join(satir.strip() for satir in metin.splitlines() if satir.strip())

# ------------------------------------------------------------ Veri okuma


def ornekleri_yukle(etiket_gerekli: bool) -> list[dict]:
    with VERI_DOSYASI.open(encoding="utf-8-sig", newline="") as f:
        ornekler = list(csv.DictReader(f))

    eksik, hatali = [], []
    for o in ornekler:
        etiket = (o.get("dogru_kategori") or "").strip()
        bulunan = kategoriyi_bul(etiket) if etiket else None
        if not etiket:
            eksik.append(o["id"])
        elif bulunan is None or sade(etiket) != sade(bulunan):
            hatali.append(f'{o["id"]} ("{etiket}")')
        else:
            o["dogru_kategori"] = bulunan

    if etiket_gerekli and (eksik or hatali):
        mesaj = "Doğru cevap listesi tamamlanmamış (veri/basliklar.csv).\n"
        if eksik:
            mesaj += f"  Son sütunu boş satırlar: {', '.join(eksik)}\n"
        if hatali:
            mesaj += f"  Tanınmayan kategori yazılmış satırlar: {', '.join(hatali)}\n"
        mesaj += "  Her satırın sonuna Spor, Ekonomi, Teknoloji veya Sağlık yaz (README.md > Adım 1)."
        cik(mesaj)
    return ornekler


def promptlari_yukle() -> list[tuple[str, str]]:
    """promptlar/ klasöründeki .txt dosyalarını sırayla okur: [(ad, şablon), ...]"""
    promptlar = []
    for dosya in sorted(PROMPT_KLASORU.glob("*.txt")):
        sablon = dosya.read_text(encoding="utf-8")
        if "{baslik}" not in sablon:
            cik(f"{dosya.name} dosyasında {{baslik}} yer tutucusu yok.")
        promptlar.append((PROMPT_ADLARI.get(dosya.stem, dosya.stem), sablon))
    if not promptlar:
        cik("promptlar/ klasöründe hiç .txt dosyası yok.")
    return promptlar

# ------------------------------------------------------------- Model çağrısı


def istemci_olustur() -> genai.Client:
    """Gemini istemcisi. Yine de sınıra takılırsa uzun aralıklarla birkaç kez tekrar dener."""
    try:
        return genai.Client(http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(
            attempts=4, initial_delay=20, max_delay=60, http_status_codes=[429, 500, 502, 503, 504])))
    except ValueError:
        cik("Gemini API anahtarı bulunamadı. .env dosyasına GEMINI_API_KEY satırını ekle (README.md > Kurulum).")


_son_istek = 0.0


def sira_bekle() -> None:
    """Dakikalık sınırı aşmamak için iki istek arasında en az ISTEK_ARALIGI saniye bırakır."""
    global _son_istek
    bekle = _son_istek + ISTEK_ARALIGI - time.monotonic()
    if bekle > 0:
        time.sleep(bekle)
    _son_istek = time.monotonic()


def modele_sor(istemci: genai.Client, prompt: str, sicaklik: float) -> str:
    sira_bekle()
    yanit = istemci.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(temperature=sicaklik, max_output_tokens=MAX_TOKENS),
    )
    return (yanit.text or "").strip()


def api_hatasini_acikla(e: errors.APIError) -> str:
    mesaj = (e.message or "").lower()
    if e.code == 400 and "api key" in mesaj:
        return "API anahtarı geçersiz. .env dosyasındaki GEMINI_API_KEY değerini kontrol et."
    if e.code == 403:
        return "Bu API anahtarının izni yok. Anahtarı aistudio.google.com/apikey adresinden yeniden oluştur."
    if e.code == 404:
        return f'"{MODEL}" modeli bulunamadı. .env dosyasındaki LLM_MODEL satırıyla başka bir model dene.'
    if e.code == 429:
        return ("Ücretsiz kullanım sınırına takıldın. Dakikalık sınırsa birkaç dakika bekleyip tekrar dene. "
                "Günlük sınırsa ertesi gün sıfırlanır ya da .env dosyasında başka bir model dene.")
    if e.code >= 500:
        return f"Google tarafında geçici bir sorun var ({e.code}). Biraz sonra tekrar dene."
    return f"API hatası ({e.code}): {e.message}"

# -------------------------------------------------------- Dosyaya yazma


def csv_yaz(dosya: Path, satirlar: list[dict]) -> None:
    # utf-8-sig: Excel'de de Türkçe karakterler düzgün görünsün
    with dosya.open("w", encoding="utf-8-sig", newline="") as f:
        yazici = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        yazici.writeheader()
        yazici.writerows(satirlar)


def bulgulari_guncelle(isaret: str, icerik: str) -> None:
    """bulgular.md içindeki işaretli bölümü yeni tabloyla değiştirir."""
    if not BULGULAR_DOSYASI.exists():
        return
    metin = BULGULAR_DOSYASI.read_text(encoding="utf-8")
    bas, son = f"<!-- {isaret}:BASLA -->", f"<!-- {isaret}:BITIR -->"
    if bas not in metin or son not in metin:
        return
    once, kalan = metin.split(bas, 1)
    _, sonra = kalan.split(son, 1)
    BULGULAR_DOSYASI.write_text(f"{once}{bas}\n{icerik}\n{son}{sonra}", encoding="utf-8")

# ------------------------------------------------------------ Ana test


def kayitli_cevaplari_yukle() -> dict[tuple[str, str], str]:
    """Önceki çalıştırmanın detay.csv dosyasındaki cevapları okur: {(prompt, id): cevap}"""
    if not DETAY_DOSYASI.exists():
        cik("detay.csv yok. Önce testi çalıştır: python calistir.py")
    with DETAY_DOSYASI.open(encoding="utf-8-sig", newline="") as f:
        return {(r["prompt"], r["id"]): r["model_cevabi"].replace(" / ", "\n") for r in csv.DictReader(f)}


def ana_test(istemci: genai.Client | None, ornekler: list[dict], promptlar: list[tuple[str, str]],
             kayitli: dict[tuple[str, str], str] | None = None) -> None:
    """Promptları modele sorup puanlar. `kayitli` verilirse model çağrılmaz, kayıtlı cevaplar puanlanır."""
    n = len(ornekler)
    print(baslik("Prompt Mühendisliği Atölyesi · Ana test"))
    if kayitli is None:
        print(soluk(f"{len(promptlar)} prompt × {n} başlık · model {MODEL} · temperature {ANA_TEST_SICAKLIGI:g}"))
        sure = round(len(promptlar) * n * ISTEK_ARALIGI / 60) + 1
        print(soluk(f"Ücretsiz sürümün dakika sınırı yüzünden istekler arasında {ISTEK_ARALIGI:g} sn beklenir · ~{sure} dakika\n"))
    else:
        print(soluk("detay.csv'deki kayıtlı cevaplar yeniden puanlanıyor (model çağrılmaz)\n"))

    detay, ozet, tablo = [], [], []
    for ad, sablon in promptlar:
        print(f"  {ad:<20}", end="", flush=True)
        dogru = format_uyan = 0
        yanlislar = []
        for o in ornekler:
            if kayitli is None:
                cevap = modele_sor(istemci, sablon.replace("{baslik}", o["baslik"]), ANA_TEST_SICAKLIGI)
            elif (ad, o["id"]) in kayitli:
                cevap = kayitli[(ad, o["id"])]
            else:
                cik(f'detay.csv içinde "{ad}" promptunun #{o["id"]} cevabı yok. Testi yeniden çalıştır.')
            tahmin = kategoriyi_bul(cevap) or "-"
            dogru_mu = tahmin == o["dogru_kategori"]
            uygun = format_uygun_mu(cevap)
            dogru += dogru_mu
            format_uyan += uygun
            if not dogru_mu:
                yanlislar.append(f'#{o["id"]}→{tahmin}')
            print(basari("✓") if dogru_mu else hata("✗"), end="", flush=True)
            detay.append({
                "prompt": ad,
                "id": o["id"],
                "baslik": o["baslik"],
                "dogru_kategori": o["dogru_kategori"],
                "tahmin": tahmin,
                "dogru_mu": "evet" if dogru_mu else "hayır",
                "format_uygun": "evet" if uygun else "hayır",
                "model_cevabi": tek_satir(cevap),
            })

        renkli = basari if dogru == n else (hata if dogru < n / 2 else str)
        print(f"  {renkli(f'{dogru:>2}/{n} doğru')}  ·  format {format_uyan:>2}/{n}")
        if yanlislar:
            print(soluk(f"  {'':<20}yanlış: {', '.join(yanlislar)}"))

        ozet.append({
            "prompt": ad,
            "dogru_sayisi": dogru,
            "ornek_sayisi": n,
            "basari_yuzdesi": round(100 * dogru / n),
            "formata_uyan": format_uyan,
            "model": MODEL,
            "temperature": ANA_TEST_SICAKLIGI,
        })
        tablo.append(f"| {ad} | {dogru}/{n} | %{round(100 * dogru / n)} | {format_uyan}/{n} | "
                     f"{', '.join(yanlislar) or '-'} |")

    csv_yaz(SONUC_DOSYASI, ozet)
    csv_yaz(DETAY_DOSYASI, detay)
    bulgulari_guncelle("ANA-TEST", "\n".join([
        f"_Model: `{MODEL}` · temperature {ANA_TEST_SICAKLIGI:g} · {time.strftime('%d.%m.%Y')}_",
        "",
        "| Prompt | Doğru | Başarı | Formata uyan | Yanlışlar (örnek → modelin cevabı) |",
        "|---|---|---|---|---|",
        *tablo,
    ]))

    en_iyi = max(ozet, key=lambda s: (s["dogru_sayisi"], s["formata_uyan"]))
    print()
    print(basari(f"En iyi sonuç: {en_iyi['prompt']} ({en_iyi['dogru_sayisi']}/{n})"))
    print(soluk(f"Kaydedildi: {SONUC_DOSYASI.name}, {DETAY_DOSYASI.name}, {BULGULAR_DOSYASI.name} (tablo)"))

# --------------------------------------------------------- Tekrar testi


def tekrar_testi(istemci: genai.Client, ornekler: list[dict], promptlar: list[tuple[str, str]]) -> None:
    secilen = [p for p in promptlar if p[0] in TEKRAR_PROMPTLARI] or promptlar
    n = len(ornekler)
    cagri = len(TEKRAR_SICAKLIKLARI) * len(secilen) * n * 2
    print(baslik("Prompt Mühendisliği Atölyesi · Tekrar testi"))
    print(soluk(f"Her prompt iki kez çalışır, cevaplar karşılaştırılır · {cagri} istek · "
                f"~{round(cagri * ISTEK_ARALIGI / 60) + 1} dakika\n"))

    satirlar, tablo = [], []
    for sicaklik in TEKRAR_SICAKLIKLARI:
        print(baslik(f"  Temperature {sicaklik:g}"))
        for ad, sablon in secilen:
            print(f"    {ad:<20}", end="", flush=True)
            metni_degisen = kategorisi_degisen = 0
            for o in ornekler:
                prompt = sablon.replace("{baslik}", o["baslik"])
                birinci = modele_sor(istemci, prompt, sicaklik)
                ikinci = modele_sor(istemci, prompt, sicaklik)
                ayni = birinci == ikinci
                metni_degisen += not ayni
                kategorisi_degisen += kategoriyi_bul(birinci) != kategoriyi_bul(ikinci)
                print(soluk("·") if ayni else hata("≠"), end="", flush=True)
            print(f"  metni değişen {metni_degisen:>2}/{n}  ·  kategorisi değişen {kategorisi_degisen:>2}/{n}")
            satirlar.append({
                "temperature": sicaklik,
                "prompt": ad,
                "metni_degisen": metni_degisen,
                "kategorisi_degisen": kategorisi_degisen,
                "ornek_sayisi": n,
                "model": MODEL,
            })
            tablo.append(f"| {sicaklik:g} | {ad} | {metni_degisen}/{n} | {kategorisi_degisen}/{n} |")

    csv_yaz(TEKRAR_DOSYASI, satirlar)
    bulgulari_guncelle("TEKRAR-TESTI", "\n".join([
        f"_Model: `{MODEL}` · {time.strftime('%d.%m.%Y')}_",
        "",
        "| Temperature | Prompt | Cevap metni değişen | Kategorisi değişen |",
        "|---|---|---|---|",
        *tablo,
    ]))
    print()
    print(soluk(f"Kaydedildi: {TEKRAR_DOSYASI.name}, {BULGULAR_DOSYASI.name} (tablo)"))

# ------------------------------------------------------------------ main


def main() -> None:
    ayristirici = argparse.ArgumentParser(
        description="Aynı haber başlıklarını 4 farklı promptla sınıflandırıp sonuçları karşılaştırır.")
    secenek = ayristirici.add_mutually_exclusive_group()
    secenek.add_argument("--tekrar", action="store_true",
                         help="promptları iki kez çalıştırıp cevapların değişip değişmediğini ölçer")
    secenek.add_argument("--yeniden-puanla", action="store_true",
                         help="modeli çağırmadan detay.csv'deki kayıtlı cevapları yeniden puanlar")
    args = ayristirici.parse_args()

    ornekler = ornekleri_yukle(etiket_gerekli=not args.tekrar)
    promptlar = promptlari_yukle()
    if args.yeniden_puanla:
        ana_test(None, ornekler, promptlar, kayitli=kayitli_cevaplari_yukle())
        return
    istemci = istemci_olustur()

    try:
        if args.tekrar:
            tekrar_testi(istemci, ornekler, promptlar)
        else:
            ana_test(istemci, ornekler, promptlar)
    except errors.APIError as e:
        print()
        cik(api_hatasini_acikla(e))
    except KeyboardInterrupt:
        print("\nDurduruldu.")
        sys.exit(130)
    except Exception as e:
        if type(e).__module__.split(".")[0] in ("httpx", "httpx2", "httpcore", "httpcore2", "requests", "urllib3"):
            print()
            cik("Google'a ulaşılamadı. İnternet bağlantını kontrol et.")
        raise


if __name__ == "__main__":
    main()
