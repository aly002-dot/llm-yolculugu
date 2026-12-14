# 03 · Ders Notu Özetleyici

> **Bu araç, üniversite öğrencileri için uzun ve dağınık ders notlarını sınav öncesi hızlıca tekrar edilebilecek, başlıklı ve maddeli bir özete dönüştürür.**

**Girdi:** Düz metin ders notu (`.txt`) · **Çıktı:** Markdown özet (`.md`)

## Nasıl kullanılır?

> Kurulumu yapmadıysan önce ana klasördeki [README](../README.md#kurulum) dosyasına bak.

```powershell
cd 03-metin-araci
python ozetle.py ornekler/01-fotosentez.txt
```

Özet aynı klasöre `01-fotosentez_ozet.md` adıyla kaydedilir.

| Komut | Ne yapar? |
|---|---|
| `python ozetle.py notum.txt` | `notum_ozet.md` dosyasını oluşturur |
| `python ozetle.py notum.txt -o ozet.md` | Özeti istediğin dosyaya yazar |
| `python ozetle.py notum.txt -t 0.5` | Başka bir temperature değeriyle (0 ile 1 arası) özetler |
| `python ozetle.py notum.txt --deney` | 0, 0.5 ve 1 temperature değerleriyle üç ayrı özet üretir |
| `python ozetle.py -h` | Yardım metnini gösterir |

**VS Code kısayolu:** Bir `.txt` dosyası açıkken `Ctrl+Shift+P` > **Tasks: Run Task** > **Proje 3: Açık dosyayı özetle**.

## Çıktı biçimi

```markdown
# Konu başlığı

**Anahtar kavramlar:** kavram 1, kavram 2, kavram 3

## Alt başlık

- Tek satırlık madde, en fazla 20 kelime
- **Önemli terim** kalın yazılır
```

- **Uzunluk:** Notun yaklaşık %25-35'i kadar, yani boş görünmeyecek ama gereksiz ayrıntı da içermeyecek.
- **Kurallar:** [`prompt.txt`](prompt.txt) dosyasında yazılı. Model başlık ve madde aralarını bozarsa araç düzeni kendisi düzeltir.

## Kenar durumları

| Durum | Aracın davranışı |
|---|---|
| Dosya yok | "Dosya bulunamadı" der ve çıkar |
| Boş dosya ([`ornekler/bos.txt`](ornekler/bos.txt)) | "Dosya boş" der ve **modeli hiç çağırmaz** |
| 40 kelimeden kısa metin | "Özetlemeye değmez" der ve çıkar |
| UTF-8 olmayan dosya | Türkçe Windows kodlamasıyla (cp1254) okur ve uyarı verir |
| 15.000 karakterden uzun metin | Metni parçalara böler, her parçadan kısa notlar çıkarır, sonra bu notları tek özette birleştirir |
| Özet uzunluk sınırına takılırsa | "Son kısmı eksik olabilir" uyarısı verir |
| API anahtarı yoksa ya da yanlışsa | Ne yapman gerektiğini Türkçe açıklar |

## Temperature deneyi

```powershell
python ozetle.py ornekler/01-fotosentez.txt --deney
```

Deneyi [`01-fotosentez.txt`](ornekler/01-fotosentez.txt) notuyla yaptım. Çıktılar: [t0](ornekler/01-fotosentez_deney_t0.md) · [t0.5](ornekler/01-fotosentez_deney_t0.5.md) · [t1](ornekler/01-fotosentez_deney_t1.md)

| Temperature | Kelime | Gözlemim |
|---|---|---|
| 0 | 104 | Denklem, fotoliz, RuBisCO, C3 ve CAM özette var. Notun sırasına en sadık sürüm. |
| 0.5 | 107 | İçerik benzer, maddeler biraz farklı kelimelerle yazılmış. "CAM bitkileri geceleri çalışır" ifadesi, notta yazanı (stomaların gece açılması) tam yansıtmıyor. |
| 1 | 86 | En kısa sürüm. Fotoliz, sınırlayıcı faktör ve C3 bitkileri düşmüş; "klorofil kırmızı ışığı soğurur" yazıyor ama notta "mavi ve kırmızı" var. |

> **Dikkat:** Model temperature 0'da bile her çalıştırmada birebir aynı özeti vermedi; önceki denemelerde aynı not 0 ile 98 ve 104 kelimelik farklı özetler verdi. Yani tek bir denemeyle kesin sonuç çıkarmak zor, ama temperature yükseldikçe ayrıntı kaybı ve küçük hatalar arttı.

> Üç özet birebir aynı çıkarsa model temperature ayarını yok sayıyor olabilir. Bunu da tabloya not et.

**Seçtiğim değer: 0**

> **TASLAK:** Kendi cümlelerinle yaz.
>
> Özetin görevi notu sadık biçimde kısaltmak, yani burada yaratıcılık değil doğruluk istiyorum. Temperature 0'da model her adımda en olası kelimeyi seçtiği için aynı not hep aynı özeti verir ve notta olmayan bir şeyi uydurma ihtimali azalır. Temperature 1'de ifadeler çeşitlenir. Bu, hikâye ya da slogan gibi yaratıcı yazılar için iyidir, ama özet için gereksiz bir risktir.

## Örnek çıktılar

<!-- Çalıştırdıktan sonra iki özetin içeriğini aşağıya yapıştır. -->

### 1) Fotosentez · [girdi](ornekler/01-fotosentez.txt) → [çıktı](ornekler/01-fotosentez_ozet.md)

_Çalıştırınca `ornekler/01-fotosentez_ozet.md` içeriği buraya gelecek._

### 2) Newton'un hareket yasaları · [girdi](ornekler/05-newton-yasalari.txt) → [çıktı](ornekler/05-newton-yasalari_ozet.md)

_Çalıştırınca `ornekler/05-newton-yasalari_ozet.md` içeriği buraya gelecek._

## Dosyalar

| Dosya | İçerik |
|---|---|
| `ozetle.py` | Aracın kendisi (argparse ile çalışan komut satırı aracı) |
| `prompt.txt` | Modele verilen talimatlar |
| `prompt_gunlugu.md` | Her denemeden sonra promptta neyi değiştirdiğimin kaydı |
| `ornekler/` | 5 örnek ders notu, boş dosya örneği ve üretilen özetler |

## Ne öğrendim?

> **TASLAK:** Kendi cümlelerinle düzenle.

Bir aracı tasarlamadan önce "kim kullanacak, ne girecek, ne çıkacak?" sorusunu tek cümleyle cevaplamanın işi çok netleştirdiğini gördüm. argparse ile komut satırından dosya adı alıp dosyayı UTF-8 olarak okumayı ve sonucu yeni bir dosyaya yazmayı öğrendim. Temperature değerinin özette tutarlılığı, yaratıcı yazıda ise çeşitliliği etkilediğini kendi denememle gördüm. Boş dosya ya da çok uzun metin gibi kenar durumlarını önceden düşünmenin küçük bir scripti gerçek bir araca dönüştürdüğünü fark ettim. Promptu her çıktıdan sonra küçük adımlarla iyileştirmenin, tek seferde mükemmel prompt yazmaya çalışmaktan daha iyi sonuç verdiğini öğrendim.
