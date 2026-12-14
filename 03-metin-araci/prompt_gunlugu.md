# Prompt Günlüğü

Aracı 5 gerçek metinle dene ve her çıktıdan sonra promptu bir kez iyileştir (PDF'teki 4. adım). Prompt [`prompt.txt`](prompt.txt) dosyasında duruyor. Her değişiklikten sonra bu tabloya bir satır ekle ve ayrı bir commit at.

| Sürüm | Denenen metin | Çıktıda gördüğüm sorun | Prompta yaptığım değişiklik |
|---|---|---|---|
| v1 | - | - | İlk sürüm: rol, biçim kuralları (başlık, anahtar kavramlar, 3-5 bölüm, tek satırlık maddeler) ve içerik kuralları (bilgi uydurmama, giriş/kapanış cümlesi yazmama) |
| v2 | `01-fotosentez.txt` | Düzen ve uzunluk iyi (%32), ama fotosentezin genel denklemi özete hiç girmemiş. Ayrıca "Ststromada" diye bir yazım hatası var. | 6. kural "formülleri koru" yerine "notta formül, denklem, tarih veya önemli sayı varsa özete **mutlaka al**" oldu. |
| v3 | `02-sanayi-devrimi.txt` | | |
| v4 | `03-algoritma-karmasikligi.txt` | | |
| v5 | `04-enflasyon.txt` | | |
| v6 | `05-newton-yasalari.txt` | | |

## Çıktıda neye bakmalı?

- Notta olmayan bir bilgi eklenmiş mi?
- Tarih, formül ya da sayılardan biri değişmiş mi?
- Gereksiz bir giriş ya da kapanış cümlesi var mı?
- Maddeler fazla uzun mu, bölüm sayısı fazla mı?
- Sınavda sorulabilecek önemli bir bilgi atlanmış mı?
