"""
Proje 3 - Ders Notu Özetleyici

Bu araç, üniversite öğrencileri için uzun ve dağınık ders notlarını
sınav öncesi hızlıca tekrar edilebilecek, başlıklı ve maddeli bir özete dönüştürür.

Kullanım:
    python ozetle.py notum.txt               ->  notum_ozet.md
    python ozetle.py notum.txt -o ozet.md    ->  çıktı dosyasını sen seç
    python ozetle.py notum.txt -t 0.5        ->  farklı bir temperature ile özetle
    python ozetle.py notum.txt --deney       ->  0 / 0.5 / 1 temperature ile üç özet üretir
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

# ----------------------------------------------------------------- Ayarlar

KLASOR = Path(__file__).resolve().parent
KOK = KLASOR.parent
PROMPT_DOSYASI = KLASOR / "prompt.txt"

VARSAYILAN_SICAKLIK = 0.0           # Neden 0? README.md > "Temperature deneyi"
DENEY_SICAKLIKLARI = (0.0, 0.5, 1.0)
EN_AZ_KELIME = 40                   # Bundan kısa metni özetlemenin anlamı yok
PARCALAMA_SINIRI = 15_000           # Karakter. Daha uzun metinler parça parça özetlenir
PARCA_BOYU = 8_000                  # Her parçanın en fazla karakter sayısı
MAX_TOKENS = 2_000

ARA_OZET_PROMPTU = (
    "Aşağıdaki metin, uzun bir ders notunun {sira}/{toplam}. parçası. "
    "Bu parçadaki önemli bilgileri (tanımlar, formüller, tarihler, neden-sonuç ilişkileri) "
    "kısa maddeler halinde çıkar. Sadece metinde yazanları kullan, yorum ekleme."
)

load_dotenv(KOK / ".env")
if os.environ.get("ANTHROPIC_API_KEY") == "":
    del os.environ["ANTHROPIC_API_KEY"]  # Boş anahtar "ant auth login" girişini engellemesin
MODEL = os.environ.get("LLM_MODEL") or "claude-haiku-4-5"

# ------------------------------------------------------- Terminal renkleri
# Üç renk: camgöbeği = başlık/uyarı, yeşil = başarılı, kırmızı = hata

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
def uyari(m: str) -> None: print(_boya("96", "  Uyarı: ") + m)


class AracHatasi(Exception):
    """Kullanıcıya düz bir mesajla gösterilecek, beklenen hatalar (boş dosya gibi)."""


def cik(mesaj: str) -> None:
    print(hata("Hata: ") + mesaj, file=sys.stderr)
    sys.exit(1)


def goster(yol: Path) -> str:
    """Yolu, terminalde kısa görünsün diye bulunduğun klasöre göre yazar."""
    try:
        return os.path.relpath(yol)
    except ValueError:  # Windows'ta farklı sürücüler
        return str(yol)

# ---------------------------------------------------------- Dosya işlemleri


def metni_oku(yol: Path) -> tuple[str, str | None]:
    """Dosyayı okur. Önce UTF-8 dener, olmazsa Türkçe Windows kodlamasıyla (cp1254) okur."""
    if not yol.exists():
        raise AracHatasi(f"Dosya bulunamadı: {yol}")
    if yol.is_dir():
        raise AracHatasi(f"Bu bir klasör, dosya değil: {yol}")
    ham = yol.read_bytes()
    try:
        return ham.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        return ham.decode("cp1254", errors="replace"), "Dosya UTF-8 değil, Windows-1254 (Türkçe) olarak okundu."


def cikti_yolu(girdi: Path, ek: str) -> Path:
    return girdi.with_name(f"{girdi.stem}_{ek}.md")


def kaydet(yol: Path, ozet: str, kaynak: Path, sicaklik: float) -> None:
    # Sondaki not Markdown'da görünmez; hangi ayarla üretildiğini hatırlatır.
    dipnot = f"\n<!-- kaynak: {kaynak.name} · model: {MODEL} · temperature: {sicaklik:g} -->\n"
    yol.write_text(ozet + dipnot, encoding="utf-8")

# ---------------------------------------------------------- Metin işlemleri


def kelime_say(metin: str) -> int:
    return len(re.findall(r"\w+", metin))


def hedef_uzunluk(kelime: int) -> tuple[int, int]:
    """Özetin hedef uzunluğu: notun yaklaşık %25-35'i (en az 50, en çok 500 kelime)."""
    alt = min(max(50, round(kelime * 0.25)), 400)
    ust = min(max(alt + 30, round(kelime * 0.35)), 500)
    return alt, ust


def _uzun_paragrafi_bol(paragraf: str, boy: int):
    while len(paragraf) > boy:
        kesim = paragraf.rfind(" ", 0, boy)
        kesim = kesim if kesim > 0 else boy
        yield paragraf[:kesim].strip()
        paragraf = paragraf[kesim:].strip()
    if paragraf:
        yield paragraf


def parcalara_bol(metin: str, boy: int = PARCA_BOYU) -> list[str]:
    """Metni paragraf sınırlarından, her biri en fazla `boy` karakter olan parçalara böler."""
    parcalar, simdiki = [], ""
    for paragraf in re.split(r"\n\s*\n", metin):
        for dilim in _uzun_paragrafi_bol(paragraf.strip(), boy):
            if simdiki and len(simdiki) + len(dilim) + 2 > boy:
                parcalar.append(simdiki)
                simdiki = dilim
            else:
                simdiki = f"{simdiki}\n\n{dilim}" if simdiki else dilim
    if simdiki:
        parcalar.append(simdiki)
    return parcalar


def duzenle(ozet: str) -> str:
    """Model çıktısının düzenini garantiler: başlıkların etrafında birer boş satır,
    maddeler arasında boşluk yok, fazla boş satır ve kod bloğu işaretleri yok."""
    satirlar = [s.rstrip() for s in ozet.strip().splitlines()]
    if satirlar and satirlar[0].startswith("```"):
        satirlar = satirlar[1:]
    if satirlar and satirlar[-1].startswith("```"):
        satirlar = satirlar[:-1]

    sonuc: list[str] = []
    for satir in satirlar:
        satir = re.sub(r"^\s*[*•]\s+", "- ", satir)  # "* madde" / "• madde" -> "- madde"
        if satir.startswith("#"):
            if sonuc and sonuc[-1]:
                sonuc.append("")
            sonuc += [satir, ""]
        elif not satir.strip():
            if sonuc and sonuc[-1]:
                sonuc.append("")
        else:
            if sonuc and not sonuc[-1] and len(sonuc) > 1 \
                    and sonuc[-2].startswith("- ") and satir.startswith("- "):
                sonuc.pop()  # iki madde arasındaki boş satırı sil
            sonuc.append(satir)
    while sonuc and not sonuc[-1]:
        sonuc.pop()
    return "\n".join(sonuc) + "\n"

# ------------------------------------------------------------- Model çağrısı


def modele_sor(istemci: anthropic.Anthropic, sistem: str, kullanici: str, sicaklik: float) -> str:
    yanit = istemci.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=sistem,
        messages=[{"role": "user", "content": kullanici}],
        # Bu SDK sürümünde (1.x) temperature ayrı bir parametre değil; extra_body ile gidiyor.
        extra_body={"temperature": sicaklik},
    )
    if yanit.stop_reason == "refusal":
        raise AracHatasi("Model bu metni özetlemeyi reddetti.")
    if yanit.stop_reason == "max_tokens":
        uyari("Özet uzunluk sınırına takıldı, son kısmı eksik olabilir.")
    return "".join(b.text for b in yanit.content if b.type == "text").strip()


def ozetle(istemci: anthropic.Anthropic, metin: str, sicaklik: float, sessiz: bool = False) -> str:
    sistem = PROMPT_DOSYASI.read_text(encoding="utf-8")
    alt, ust = hedef_uzunluk(kelime_say(metin))

    # Uzun metin: önce her parçadan kısa notlar çıkar, sonra bu notları tek özete dönüştür.
    if len(metin) > PARCALAMA_SINIRI:
        parcalar = parcalara_bol(metin)
        notlar = []
        for sira, parca in enumerate(parcalar, 1):
            if not sessiz:
                print(soluk(f"  Parça {sira}/{len(parcalar)} özetleniyor..."))
            ara_prompt = ARA_OZET_PROMPTU.format(sira=sira, toplam=len(parcalar))
            notlar.append(modele_sor(istemci, ara_prompt, parca, sicaklik))
        metin = "\n\n".join(notlar)

    kullanici = f"Hedef uzunluk: yaklaşık {alt}-{ust} kelime.\n\n<ders_notu>\n{metin}\n</ders_notu>"
    return duzenle(modele_sor(istemci, sistem, kullanici, sicaklik))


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

# ------------------------------------------------------------- Çalıştırma


def tek_ozet(istemci, girdi: Path, metin: str, cikti: Path | None, sicaklik: float) -> None:
    if len(metin) > PARCALAMA_SINIRI:
        uyari(f"Metin uzun, {len(parcalara_bol(metin))} parçaya bölünerek özetlenecek.")
    print(soluk("  Özetleniyor..."))
    baslangic = time.perf_counter()
    ozet = ozetle(istemci, metin, sicaklik)
    sure = time.perf_counter() - baslangic

    yol = cikti or cikti_yolu(girdi, "ozet")
    kaydet(yol, ozet, girdi, sicaklik)
    giris, cikis = kelime_say(metin), kelime_say(ozet)
    print(basari(f"✓ Özet kaydedildi: {goster(yol)}"))
    print(soluk(f"  {giris} kelime → {cikis} kelime (%{round(100 * cikis / giris)}) · {sure:.1f} sn"))


def deney_yap(istemci, girdi: Path, metin: str) -> None:
    print(soluk("  Temperature deneyi: aynı not üç kez özetlenecek\n"))
    for sicaklik in DENEY_SICAKLIKLARI:
        print(f"  temperature {sicaklik:<4g}", end="", flush=True)
        baslangic = time.perf_counter()
        ozet = ozetle(istemci, metin, sicaklik, sessiz=True)
        sure = time.perf_counter() - baslangic
        yol = cikti_yolu(girdi, f"deney_t{sicaklik:g}")
        kaydet(yol, ozet, girdi, sicaklik)
        print(f"{kelime_say(ozet):>5} kelime  {sure:>5.1f} sn  →  {goster(yol)}")
    print()
    print(basari("✓ Üç özet kaydedildi."))
    print(soluk("  Karşılaştırmak için VS Code'da iki dosyayı seç > sağ tık > Compare Selected"))


def main() -> None:
    ayristirici = argparse.ArgumentParser(
        prog="ozetle.py",
        description="Ders notunu başlıklı ve maddeli bir özete dönüştürür.")
    ayristirici.add_argument("dosya", type=Path, help="özetlenecek ders notu (.txt)")
    ayristirici.add_argument("-o", "--cikti", type=Path,
                             help="özetin kaydedileceği dosya (varsayılan: <dosya>_ozet.md)")
    ayristirici.add_argument("-t", "--temperature", type=float, default=VARSAYILAN_SICAKLIK,
                             help=f"0 ile 1 arası (varsayılan: {VARSAYILAN_SICAKLIK:g})")
    ayristirici.add_argument("--deney", action="store_true",
                             help="aynı notu 0, 0.5 ve 1 temperature ile üç kez özetler")
    args = ayristirici.parse_args()

    if not 0 <= args.temperature <= 1:
        ayristirici.error("temperature 0 ile 1 arasında olmalı")
    if args.deney and args.cikti:
        ayristirici.error("--deney ile -o birlikte kullanılamaz")

    try:
        metin, okuma_uyarisi = metni_oku(args.dosya)
        if not metin.strip():
            raise AracHatasi("Dosya boş, özetlenecek bir metin yok. Model çağrılmadı.")
        kelime = kelime_say(metin)
        if kelime < EN_AZ_KELIME:
            raise AracHatasi(f"Metin çok kısa ({kelime} kelime), özetlemeye değmez. "
                             f"En az {EN_AZ_KELIME} kelime gerekli.")

        print(baslik("Ders Notu Özetleyici"))
        print(f"  Girdi : {goster(args.dosya)} · {kelime} kelime")
        sicaklik_yazisi = "0 / 0.5 / 1" if args.deney else f"{args.temperature:g}"
        print(f"  Model : {MODEL} · temperature {sicaklik_yazisi}")
        if okuma_uyarisi:
            uyari(okuma_uyarisi)

        istemci = anthropic.Anthropic()
        if args.deney:
            deney_yap(istemci, args.dosya, metin)
        else:
            tek_ozet(istemci, args.dosya, metin, args.cikti, args.temperature)

    except AracHatasi as e:
        cik(str(e))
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
