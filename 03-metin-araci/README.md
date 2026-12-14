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

Özetin görevi notu sadık biçimde kısaltmak, yani burada yaratıcılık değil doğruluk istiyorum. Temperature 0'da model en olası kelimeleri seçtiği için notta olmayan bir şeyi uydurma ihtimali azalır. Denememde de en eksiksiz ve en doğru özet temperature 0'da çıktı. Temperature 1'de ise bilgiler düştü ve "mavi ve kırmızı ışık" yerine sadece "kırmızı ışık" yazmak gibi küçük hatalar oldu. Yüksek temperature hikâye ya da slogan gibi yaratıcı yazılar için iyidir, ama özet için gereksiz bir risktir.

## Örnek çıktılar

### 1) Fotosentez · [girdi](ornekler/01-fotosentez.txt) → [çıktı](ornekler/01-fotosentez_ozet.md)

> #### Fotosentez ve Evreleri
>
> **Anahtar kavramlar:** kloroplast, tilakoit, Calvin döngüsü, RuBisCO, fotofosforilasyon
>
> ##### Genel Özellikler ve Yer
>
> - **Fotosentez**, ışık enerjisini kimyasal bağ enerjisine dönüştürür.
> - Açığa çıkan oksijen **sudan** gelir, karbondioksitten gelmez.
> - Olay **kloroplast** organelinde, özellikle tilakoit zar ve stroma kısımlarında gerçekleşir.
>
> ##### Tepkime Evreleri
>
> - **Işığa bağımlı** tepkimeler tilakoit zarında gerçekleşir ve fotofosforilasyon ile ATP üretilir.
> - **Işıktan bağımsız** tepkimeler stromada gerçekleşir ve Calvin döngüsü olarak adlandırılır.
> - **RuBisCO** enzimi karbon fiksasyonunu gerçekleştirir ve RuBP ile CO2 birleşir.
>
> ##### Etki Eden Faktörler ve Bitki Tipleri
>
> - Sıcaklık, **enzim** yapısını bozarak fotosentez hızını doğrudan etkiler.
> - **C3**, C4 ve CAM bitkileri farklı ortamlara ve kuraklık şartlarına uyum sağlar.

### 2) Newton'un hareket yasaları · [girdi](ornekler/05-newton-yasalari.txt) → [çıktı](ornekler/05-newton-yasalari_ozet.md)

> #### Newton'un Hareket Yasaları
>
> **Anahtar kavramlar:** kuvvet, eylemsizlik, etki-tepki, sürtünme, ivme
>
> ##### Temel Kavramlar ve Yasa
>
> - **Kuvvet** cisimlerin hareket durumunu değiştiren vektörel etkidir.
> - Net kuvvet sıfırsa cisim **sabit hızla** hareket eder.
> - **Eylemsizlik** cismin hareket durumunu koruma eğilimidir.
> - Net kuvvet sıfır demek cismin durduğu anlamına gelmez.
>
> ##### Hareket Denklemleri
>
> - İkinci yasa formülü **F_net = m · a** şeklindedir.
> - Ağırlık formülü **G = m · g** olarak hesaplanır.
> - **Kütle** değişmezken ağırlık bulunduğu yere göre değişir.
> - Sürtünme kuvveti formülü **Fs = k · N** kadardır.
>
> ##### Etki ve Sürtünme
>
> - **Etki-tepki** kuvvetleri farklı cisimlere etki eder.
> - Sürtünme kuvveti yüzeyin cinsine ve **tepki kuvvetine** bağlıdır.
> - Sürtünme kuvveti yüzey alanına bağlı değildir.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `ozetle.py` | Aracın kendisi (argparse ile çalışan komut satırı aracı) |
| `prompt.txt` | Modele verilen talimatlar |
| `prompt_gunlugu.md` | Her denemeden sonra promptta neyi değiştirdiğimin kaydı |
| `ornekler/` | 5 örnek ders notu, boş dosya örneği ve üretilen özetler |

## Ne öğrendim?

Aracı tasarlamadan önce "kim kullanacak, ne girecek, ne çıkacak?" sorusunu tek cümleyle cevaplamak işi çok netleştirdi. argparse ile komut satırından dosya adı almayı, dosyayı UTF-8 ile okuyup sonucu yeni bir dosyaya yazmayı öğrendim. Promptu beş notla adım adım iyileştirdim; en öğretici kısım, uzunluk kuralının işe yaramadığını ve asıl sorunun biçim kurallarında olduğunu görmekti. Model bazı kurallara (kalın yazı sayısı gibi) prompt ne derse desin tam uymadı, bu yüzden bu tür kesin kuralları kodla garanti etmenin daha güvenilir olduğunu öğrendim. Temperature arttıkça özetlerde ayrıntı kaybı ve küçük hatalar arttı, ama model temperature 0'da bile her seferinde birebir aynı özeti vermedi.
