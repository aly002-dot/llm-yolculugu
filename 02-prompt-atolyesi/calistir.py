"""
Proje 2 - Prompt Mühendisliği Atölyesi

Aynı 10 haber başlığını 4 farklı promptla modele sınıflandırtır ve
her promptun kaç örnekte doğru cevap verdiğini ölçer.

Kullanım:
    python calistir.py            Ana test (temperature 0)  -> sonuclar.csv, detay.csv
    python calistir.py --tekrar   Her promptu iki kez çalıştırıp cevapların
                                  değişip değişmediğine bakar -> tekrar_testi.csv
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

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
MAX_TOKENS = 300

load_dotenv(KOK / ".env")
if os.environ.get("ANTHROPIC_API_KEY") == "":
    del os.environ["ANTHROPIC_API_KEY"]  # Boş anahtar "ant auth login" girişini engellemesin
MODEL = os.environ.get("LLM_MODEL") or "claude-haiku-4-5"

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


def kategoriyi_bul(metin: str) -> str | None:
    """Metinde ilk geçen kategori adını döndürür. Hiçbiri yoksa None."""
    s = sade(metin)
    bulunanlar = [(s.find(sade(k)), k) for k in KATEGORILER if sade(k) in s]
    return min(bulunanlar)[1] if bulunanlar else None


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


def modele_sor(istemci: anthropic.Anthropic, prompt: str, sicaklik: float) -> str:
    yanit = istemci.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "user", "content": prompt}],
        # Bu SDK sürümünde (1.x) temperature ayrı bir parametre değil; extra_body ile gidiyor.
        extra_body={"temperature": sicaklik},
    )
    return "".join(b.text for b in yanit.content if b.type == "text").strip()


def api_hatasini_acikla(e: Exception) -> str:
    if isinstance(e, anthropic.AuthenticationError):
        return "API anahtarı geçersiz. .env dosyasındaki ANTHROPIC_API_KEY değerini kontrol et."
    if isinstance(e, anthropic.PermissionDeniedError):
        return "Bu API anahtarının bu işlem için izni yok."
    if isinstance(e, anthropic.NotFoundError):
        return f'"{MODEL}" modeli bulunamadı. .env dosyasındaki LLM_MODEL değerini kontrol et.'
    if isinstance(e, anthropic.RateLimitError):
        return "Çok sık istek gönderildi. Bir dakika bekleyip tekrar dene."
    if isinstance(e, anthropic.BadRequestError):
        if "credit balance" in str(e).lower():
            return "Anthropic hesabında kredi yok. Console > Billing bölümünden kredi yükle."
        return f"İstek reddedildi: {e.message}"
    if isinstance(e, anthropic.APIStatusError):
        return f"API hatası ({e.status_code}): {e.message}"
    if isinstance(e, anthropic.APIConnectionError):
        return "API'ye ulaşılamadı. İnternet bağlantını kontrol et."
    return f"Beklenmeyen hata: {e}"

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


def ana_test(istemci: anthropic.Anthropic, ornekler: list[dict], promptlar: list[tuple[str, str]]) -> None:
    n = len(ornekler)
    print(baslik("Prompt Mühendisliği Atölyesi · Ana test"))
    print(soluk(f"{len(promptlar)} prompt × {n} başlık · model {MODEL} · temperature {ANA_TEST_SICAKLIGI:g}\n"))

    detay, ozet, tablo = [], [], []
    for ad, sablon in promptlar:
        print(f"  {ad:<20}", end="", flush=True)
        dogru = format_uyan = 0
        yanlislar = []
        for o in ornekler:
            cevap = modele_sor(istemci, sablon.replace("{baslik}", o["baslik"]), ANA_TEST_SICAKLIGI)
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


def tekrar_testi(istemci: anthropic.Anthropic, ornekler: list[dict], promptlar: list[tuple[str, str]]) -> None:
    n = len(ornekler)
    cagri = len(TEKRAR_SICAKLIKLARI) * len(promptlar) * n * 2
    print(baslik("Prompt Mühendisliği Atölyesi · Tekrar testi"))
    print(soluk(f"Her prompt iki kez çalışır, cevaplar karşılaştırılır · {cagri} istek, birkaç dakika sürer\n"))

    satirlar, tablo = [], []
    for sicaklik in TEKRAR_SICAKLIKLARI:
        print(baslik(f"  Temperature {sicaklik:g}"))
        for ad, sablon in promptlar:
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
    ayristirici.add_argument("--tekrar", action="store_true",
                             help="her promptu iki kez çalıştırıp cevapların değişip değişmediğini ölçer")
    args = ayristirici.parse_args()

    ornekler = ornekleri_yukle(etiket_gerekli=not args.tekrar)
    promptlar = promptlari_yukle()
    istemci = anthropic.Anthropic()

    try:
        if args.tekrar:
            tekrar_testi(istemci, ornekler, promptlar)
        else:
            ana_test(istemci, ornekler, promptlar)
    except anthropic.APIError as e:
        print()
        cik(api_hatasini_acikla(e))
    except TypeError as e:
        if "authentication method" not in str(e):
            raise
        print()
        cik("API erişimi ayarlanmamış. Ana klasördeki README.md > Kurulum adımını yap.")
    except KeyboardInterrupt:
        print("\nDurduruldu.")
        sys.exit(130)


if __name__ == "__main__":
    main()
