# LLM Yolculuğu

LLM Proje Yol Haritası kapsamında yaptığım projeler.

| # | Proje | Ne yapıyor? |
|---|---|---|
| 02 | [Prompt Mühendisliği Atölyesi](02-prompt-atolyesi/) | Aynı görevi dört farklı promptla yaptırıp hangisinin daha iyi çalıştığını ölçer |
| 03 | [Ders Notu Özetleyici](03-metin-araci/) | Ders notlarını başlıklı ve maddeli özetlere dönüştüren bir komut satırı aracı |

## Kurulum

**1. Paketleri kur** (Python 3.10 veya üstü gerekir)

```powershell
pip install -r requirements.txt
```

**2. API erişimini ayarla.** Aşağıdaki iki yoldan birini seç:

- **A) `ant auth login`:** Anthropic'in komut satırı aracıyla tarayıcıdan giriş yaparsın, anahtar gerekmez. Windows için `ant` aracı [GitHub sürümler sayfasında](https://github.com/anthropics/anthropic-cli/releases) zip olarak bulunuyor.
- **B) API anahtarı:** Anahtarı [platform.claude.com/keys/api-keys](https://platform.claude.com/keys/api-keys) adresinden oluştur. `.env.example` dosyasını kopyalayıp adını `.env` yap ve anahtarı içine yapıştır.

API kullanımı claude.ai aboneliğinden ayrı olarak, Anthropic Console hesabından ücretlendirilir. İki projenin tüm testleri birlikte 1 doları geçmez.

## Model ve sürüm seçimi

- **Model: `claude-haiku-4-5`.** İki projede de temperature deneyi var. Anthropic'in Claude 4.7 ve sonrası modelleri temperature ayarını kabul etmiyor, Haiku 4.5 ise kabul ediyor. Hızlı ve ucuz olması da ek bir avantaj. İstersen modeli `.env` dosyasındaki `LLM_MODEL` satırıyla değiştirebilirsin.
- **Python paketi: `anthropic` 1.x.** 2.x sürümleri yeni API sürümünü kullanıyor ve orada temperature tamamen kaldırıldı. 1.x sürümünde temperature değeri `extra_body` ile gönderiliyor.

## Klasör yapısı

```text
llm-yolculugu/
├── 02-prompt-atolyesi/
│   ├── calistir.py          testi çalıştıran script
│   ├── promptlar/           4 prompt (düz metin)
│   ├── veri/basliklar.csv   10 haber başlığı ve doğru cevapları
│   ├── sonuclar.csv         çalıştırınca oluşur
│   └── bulgular.md          sonuç tablosu ve yorum
├── 03-metin-araci/
│   ├── ozetle.py            özetleyici araç
│   ├── prompt.txt           modele verilen talimatlar
│   ├── prompt_gunlugu.md    prompt iyileştirme kaydı
│   └── ornekler/            örnek ders notları ve özetler
├── requirements.txt
└── .env.example             API anahtarı şablonu
```

## VS Code ile çalışmak

Bu klasörü VS Code'da açtıktan sonra `Ctrl+Shift+P` > **Tasks: Run Task** menüsünden iki projeyi de tek tıkla çalıştırabilirsin.
