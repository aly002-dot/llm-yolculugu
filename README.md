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

**2. Ücretsiz Gemini API anahtarını al**

1. Google hesabınla [aistudio.google.com/apikey](https://aistudio.google.com/apikey) adresine gir ve **Create API key** ile bir anahtar oluştur. Kredi kartı gerekmez.
2. `.env.example` dosyasını kopyala ve kopyanın adını `.env` yap.
3. `.env` dosyasındaki `GEMINI_API_KEY=` satırına anahtarı yapıştır.

## Model seçimi

- **Model: `gemini-3.5-flash-lite`.** Ücretsiz ve hızlı bir model; istek başına yaklaşık 1 saniye sürüyor. İki projede de temperature deneyi var; Google'ın belgelerine göre Gemini 3.6 ve sonrası modeller temperature ayarını yok sayıyor, bu yüzden 3.5 sürümünü seçtim. (Daha eski olan `gemini-2.5-flash-lite` yeni kullanıcılara artık açık değil.)
- **Model değiştirmek:** `.env` dosyasındaki `LLM_MODEL` satırıyla başka bir model seçebilirsin. Seçtiğin model temperature ayarını yok sayıyorsa deneylerde fark çıkmaz; bu da not edilecek bir sonuçtur.
- **Ücretsiz sürümün sınırları:** Bu model için dakikada en fazla 15 istek gönderilebiliyor. Programlar bu yüzden istekler arasında 4,5 saniye bekler. Bekleme süresini `.env` dosyasında `ISTEK_ARALIGI_SN` satırıyla değiştirebilirsin.
- **Gizlilik:** Ücretsiz sürümde gönderilen metinleri Google kendi ürünlerini geliştirmek için kullanabiliyor. Kişisel bilgi içeren metin gönderme.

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
└── .env.example             Gemini API anahtarı şablonu
```

## VS Code ile çalışmak

Bu klasörü VS Code'da açtıktan sonra `Ctrl+Shift+P` > **Tasks: Run Task** menüsünden iki projeyi de tek tıkla çalıştırabilirsin.
