# 02 · Prompt Mühendisliği Atölyesi

Bu projede aynı işi dört farklı promptla yaptırıp hangisinin neden daha iyi çalıştığını **ölçerek** buluyoruz.

**Görev:** Bir haber başlığını dört kategoriden birine ayırmak: Spor, Ekonomi, Teknoloji, Sağlık.

## Nasıl çalıştırılır?

> Kurulumu yapmadıysan önce ana klasördeki [README](../README.md#kurulum) dosyasına bak.

### Adım 1 · Doğru cevapları yaz

Bu işlem bir kez yapılır ve yaklaşık 2 dakika sürer. [`veri/basliklar.csv`](veri/basliklar.csv) dosyasını aç ve her satırın sonundaki virgülden sonra doğru kategoriyi yaz:

```text
2,"Merkez Bankası politika faizini 250 baz puan düşürdü",<kategori>
```

Kararsız kaldığın başlıklarda promptlardaki kuralların aynısını uygula:

- Asıl konu para veya piyasa ise **Ekonomi** yaz. Haber bir spor kulübü ya da teknoloji ürünü hakkında olsa bile bu kural geçerli.
- Haber bir cihazın ya da yazılımın yaptığı bir işi anlatıyorsa **Teknoloji** yaz. Sağlıkla ilgili olsa bile bu kural geçerli.
- Haber beslenme, sakatlık veya vücut sağlığı hakkındaysa **Sağlık** yaz. Sporcularla ilgili olsa bile bu kural geçerli.

> **Bu listeyi neden AI'a yazdırmıyoruz?** Ölçümün hakemi bu liste. Modelin cevaplarını yine modelin cevaplarıyla ölçersek sonuç anlamsız olur.

### Adım 2 · Ana testi çalıştır

```powershell
python calistir.py
```

Script 40 istek gönderir (4 prompt × 10 başlık). Ücretsiz sürüm dakikada en fazla 15 istek kabul ettiği için program istekler arasında 4,5 saniye bekler; test yaklaşık 4 dakika sürer. Sonuçlar `sonuclar.csv` ve `detay.csv` dosyalarına kaydedilir, tablo da `bulgular.md` dosyasına otomatik yazılır.

### Adım 3 · Tekrar testi (isteğe bağlı)

```powershell
python calistir.py --tekrar
```

Script iki promptu (serbest cevaplı **Kısa** ve tek kelimelik **Formatlı**) temperature 0 ve 1 ile ikişer kez çalıştırır ve cevapların değişip değişmediğini sayar. Sonuç `tekrar_testi.csv` dosyasına yazılır. Toplam 80 istek gönderilir, yaklaşık 7 dakika sürer.

> Temperature 1'de de hiçbir cevap değişmiyorsa model bu ayarı yok sayıyor olabilir. Bunu da bulgulara not et.

### Adım 4 · Yorumu yaz

`bulgular.md` dosyasındaki "Neden böyle oldu?" taslağını sonuçlara göre doldur.

## Dört prompt, her seferinde tek değişiklik

| # | Dosya | Bir öncekine göre ne değişti? |
|---|---|---|
| 1 | [`1_kisa.txt`](promptlar/1_kisa.txt) | Başlangıç. Sadece soru ve kategori listesi var. |
| 2 | [`2_ayrintili.txt`](promptlar/2_ayrintili.txt) | Rol, kategori tanımları ve karar kuralları eklendi. |
| 3 | [`3_ornekli.txt`](promptlar/3_ornekli.txt) | Her kategoriden bir örnek eklendi (few-shot). |
| 4 | [`4_formatli.txt`](promptlar/4_formatli.txt) | "Yalnızca kategori adını yaz" kuralı eklendi. |

Aynı anda birden fazla şeyi değiştirseydik hangisinin işe yaradığını bilemezdik.

## Puanlama

- **Doğru:** Modelin cevaptaki kararı doğru cevapla aynı. Karar şu sırayla okunur:
  1. "Kategori: X", "son karar: X" ya da "X kategorisine girer" gibi açık karar ifadelerinin sonuncusu (model fikrini değiştirirse son kararı sayılır);
  2. böyle bir ifade yoksa kalın yazılmış ilk kategori;
  3. o da yoksa cevapta ilk geçen kategori.
- **Formata uyan:** Cevap yalnızca kategori adından oluşuyor.

Bu ikisini ayrı ölçüyoruz, çünkü model doğru kategoriyi bulup yanına uzun bir açıklama da yazabilir. Bir insan bu cevabı rahatça okur, ama bir program okumakta zorlanır. Bunu deneyerek gördük: puanlamanın ilk sürümü cevapta **ilk geçen** kategoriyi alıyordu ve uzun gerekçeli cevaplarda modelin kararı yerine tartıştığı kategoriyi okudu (ayrıntı `bulgular.md` dosyasında).

Puanlama kuralını değiştirdiysen modeli yeniden çağırmadan, kayıtlı cevapları yeniden puanlayabilirsin:

```powershell
python calistir.py --yeniden-puanla
```

## Dosyalar

| Dosya | İçerik |
|---|---|
| `calistir.py` | Testi çalıştıran script |
| `promptlar/` | Dört prompt, düz metin olarak |
| `veri/basliklar.csv` | 10 başlık ve doğru cevapları |
| `sonuclar.csv` | Her promptun kaç örnekte doğru yaptığı |
| `detay.csv` | Modelin her cevabının tamamı |
| `tekrar_testi.csv` | Tekrar testinin sonuçları |
| `bulgular.md` | Sonuç tablosu ve 5 cümlelik yorum |

## Ne öğrendim?

Bir promptun iyi olup olmadığını, doğru cevapları önceden yazılmış küçük bir test setiyle ölçebildiğimi gördüm. Her seferinde tek bir şeyi değiştirmek, kategori kurallarının iki hatayı düzelttiğini net olarak görmemi sağladı. Few-shot örneklerinin her zaman işe yaramadığını, modelin örneklerdeki kalıbı beklemediğim şekilde kopyalayabildiğini öğrendim. Serbest metin cevapları programla puanlamanın zor olduğunu yaşayarak gördüm; bu yüzden çıktı formatını belirlemek doğruluk kadar önemli. 10 örnek fikir vermeye yetiyor, ama birden fazla prompt tam puan alınca aralarındaki farkı ölçmek için daha fazla ve daha zor örnek gerekiyor.
