# Prompt Günlüğü

Aracı 5 gerçek metinle dene ve her çıktıdan sonra promptu bir kez iyileştir (PDF'teki 4. adım). Prompt [`prompt.txt`](prompt.txt) dosyasında duruyor. Her değişiklikten sonra bu tabloya bir satır ekle ve ayrı bir commit at.

| Sürüm | Denenen metin | Çıktıda gördüğüm sorun | Prompta yaptığım değişiklik |
|---|---|---|---|
| v1 | - | - | İlk sürüm: rol, biçim kuralları (başlık, anahtar kavramlar, 3-5 bölüm, tek satırlık maddeler) ve içerik kuralları (bilgi uydurmama, giriş/kapanış cümlesi yazmama) |
| v2 | `01-fotosentez.txt` | Düzen ve uzunluk iyi (%32), ama fotosentezin genel denklemi özete hiç girmemiş. Ayrıca "Ststromada" diye bir yazım hatası var. | 6. kural "formülleri koru" yerine "notta formül, denklem, tarih veya önemli sayı varsa özete **mutlaka al**" oldu. |
| v3 | `02-sanayi-devrimi.txt` | v2 işe yaradı, tarihler (1733, 1769, 1814, 1838) artık özette. Ama notta "sınavda kesin çıkar" diye işaretlenmiş Osmanlı'ya etkisi tek maddeye inmiş. Bir maddede "sermaye" iki kez geçiyor. | Yeni kural: notta "sınavda çıkar", "önemli", "dikkat" gibi işaretlenmiş kısımlar kısaltılmasın, kendi alt başlığında daha ayrıntılı verilsin. |
| v4 | `03-algoritma-karmasikligi.txt` | v3 işe yaradı, "Hocanın Vurguladığı Önemli Noktalar" ayrı bölüm oldu. Ama özet hedefin çok üstüne çıktı (175 kelime, notun %50'si; hedef %25-35). Bir maddede iki kalın ifade var. | Yeni 7. kural: hedef uzunluğa kesinlikle uyulsun, sınır aşılacaksa en az önemli maddeler çıkarılsın. |
| v5 | `04-enflasyon.txt` | v4 **işe yaramadı**, özet daha da uzadı (188 kelime, %62). Sebep: biçim kuralları (3-5 bölüm × 2-5 madde × 20 kelime) zaten hedefin üstünde; model uzunluk talimatı yerine biçim kurallarını izliyor. Formül de biraz değişmiş ("önceki dönemsel endeks"). | Bölüm ve madde sınırları küçültüldü: 3-4 bölüm, bölüm başına 2-4 madde, maddede en fazla 12 kelime. |
| v6 | `05-newton-yasalari.txt` | v5 işe yaradı, uzunluk hedefe indi (76 kelime, %24) ve formüller (F_net = m · a, G = m · g, Fs = k · N) özette. Ama kalın yazı anlamsız kelimelere uygulanmış: "**hesaplanır**", "**ile bulunur**", "**çizilmelidir**". | 5. kural netleştirildi: kalın yazı yalnızca kavram, terim ve formüllere; fiillere ve sıradan kelimelere asla. |

| v7 | 5 notun hepsi (v6 ile yeniden) | Uzunluk 5 notta da hedefe yakın (%31-37). Model "bir maddede en fazla bir kalın" kuralına uymadı, bazı maddelerde her terimi kalın yazdı; bu, kodda düzeltildi (`kalinlari_sadelestir`). Fotosentez denklemi notta yazıldığı gibi değil, LaTeX ile (`$6CO_2 ...$`) yazılmış. | 6. kurala "düz metin olarak yaz, LaTeX kullanma" eklendi. |

**Sonuç:** Promptu her çıktıdan sonra küçük adımlarla değiştirmek işe yaradı. Ama modelin bazı kurallara (kalın yazı sayısı gibi) prompt ne derse desin tam uymadığını gördüm. Bu tür kesin kuralları kodla garanti altına almak daha güvenilir.

## Çıktıda neye bakmalı?

- Notta olmayan bir bilgi eklenmiş mi?
- Tarih, formül ya da sayılardan biri değişmiş mi?
- Gereksiz bir giriş ya da kapanış cümlesi var mı?
- Maddeler fazla uzun mu, bölüm sayısı fazla mı?
- Sınavda sorulabilecek önemli bir bilgi atlanmış mı?
