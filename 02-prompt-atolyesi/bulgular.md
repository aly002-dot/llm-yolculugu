# Bulgular · Prompt Mühendisliği Atölyesi

## Proje

Haber başlıklarını dört kategoriye (Spor, Ekonomi, Teknoloji, Sağlık) ayırma görevinde aynı 10 başlığı dört farklı promptla modele sordum. Hangi promptun daha iyi çalıştığını tahmin ederek değil, ölçerek bulmaya çalıştım.

## Yöntem

- **Test seti:** `veri/basliklar.csv`. İçinde 10 başlık var ve doğru cevapları elle yazdım.
- **Promptlar:** Her prompt bir öncekinden yalnızca tek bir noktada farklı.

| # | Prompt | Bir öncekine göre tek değişiklik |
|---|---|---|
| 1 | Kısa | Yok. Sadece soru ve kategori listesi var. |
| 2 | Ayrıntılı | Rol, kategori tanımları ve kararsız kalınca uyulacak kurallar eklendi. |
| 3 | Örnekli (few-shot) | Her kategoriden bir çözülmüş örnek eklendi. |
| 4 | Formatlı | "Yalnızca kategori adını yaz" kuralı eklendi. |

- **Puanlama:** Modelin cevapta açıkça yazdığı karar (ör. "Kategori: X") doğru cevapla aynıysa cevap **doğru** sayılır. Cevap yalnızca kategori adından oluşuyorsa **formata uyan** sayılır.

## Sonuçlar

<!-- ANA-TEST:BASLA -->
_Model: `gemini-3.5-flash-lite` · temperature 0 · 14.12.2026_

| Prompt | Doğru | Başarı | Formata uyan | Yanlışlar (örnek → modelin cevabı) |
|---|---|---|---|---|
| Kısa | 8/10 | %80 | 0/10 | #6→Sağlık, #9→Ekonomi |
| Ayrıntılı | 10/10 | %100 | 5/10 | - |
| Örnekli (few-shot) | 10/10 | %100 | 0/10 | - |
| Formatlı | 10/10 | %100 | 10/10 | - |
<!-- ANA-TEST:BITIR -->

### Tekrar testi (aynı prompt iki kez)

<!-- TEKRAR-TESTI:BASLA -->
_Model: `gemini-3.5-flash-lite` · 14.12.2026_

| Temperature | Prompt | Cevap metni değişen | Kategorisi değişen |
|---|---|---|---|
| 0 | Kısa | 5/10 | 0/10 |
| 0 | Formatlı | 0/10 | 0/10 |
| 1 | Kısa | 5/10 | 0/10 |
| 1 | Formatlı | 0/10 | 0/10 |
<!-- TEKRAR-TESTI:BITIR -->

### Puanlama hakkında not

Puanlamanın ilk sürümü cevapta **ilk geçen** kategoriyi modelin kararı sayıyordu. Uzun gerekçeli cevaplarda bu yanlış sonuç verdi. Örneğin model "ilk akla gelen kategori *Spor* olabilir, ama kurallara göre... doğru kategori: **Sağlık**" yazmış, program ise Spor okumuştu. İlk çalıştırmada bu yüzden 3 doğru cevap yanlış sayıldı. Puanlamayı modelin açıkça yazdığı karara bakacak şekilde düzelttim (ayrıntı README'de). Testi iki kez çalıştırdım; düzeltilmiş puanlamayla iki çalıştırma da aynı sonucu verdi. İlk sonuçlar commit geçmişinde duruyor.

## Neden böyle oldu?

1. Kısa prompt, 10 başlıktan yalnızca iki konuya birden giren ikisinde yanıldı: akıllı saat haberine (#6) Sağlık, bankaya yapılan siber saldırı haberine (#9) Ekonomi dedi, çünkü kural olmayınca kendi yorumuyla karar verdi.
2. Ayrıntılı prompta eklediğim kategori tanımları ve "kararsız kalırsan" kuralları bu iki hatayı da düzeltti ve doğru sayısını 8'den 10'a çıkardı.
3. Ayrıntılı prompt zaten 10/10 yaptığı için few-shot örnekleri doğruluğu artıramadı; üstelik model örneklerdeki "Kategori: X" kalıbını alıp yanına uzun gerekçeler yazdı ve formata uyan cevap sayısı 5'ten 0'a düştü.
4. "Yalnızca kategori adını yaz" kuralı doğruluğu korurken formata uyan cevapları 10/10'a çıkardı; uzun cevapları programla puanlarken yaşadığım sorun, çıktı formatını belirlemenin ne kadar önemli olduğunu bizzat gösterdi.
5. Tekrar testinde temperature 0 ile 1 arasında hiç fark çıkmadı (Kısa promptta iki durumda da 5/10 cevabın cümlesi değişti ama kategorisi değişmedi, Formatlı promptta hiçbir cevap değişmedi); bu, modelin temperature ayarını büyük ihtimalle yok saydığını ve 10 örneğin, üç prompt 10/10 yaptığında aralarındaki farkı ölçmeye yetmediğini gösteriyor.
