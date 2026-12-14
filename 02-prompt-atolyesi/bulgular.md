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

- **Puanlama:** Cevapta ilk geçen kategori doğru cevapla aynıysa cevap **doğru** sayılır. Cevap yalnızca kategori adından oluşuyorsa **formata uyan** sayılır.

## Sonuçlar

<!-- ANA-TEST:BASLA -->
_Model: `gemini-3.5-flash-lite` · temperature 0 · 14.12.2026_

| Prompt | Doğru | Başarı | Formata uyan | Yanlışlar (örnek → modelin cevabı) |
|---|---|---|---|---|
| Kısa | 8/10 | %80 | 0/10 | #6→Sağlık, #9→Ekonomi |
| Ayrıntılı | 8/10 | %80 | 3/10 | #7→Spor, #8→Teknoloji |
| Örnekli (few-shot) | 9/10 | %90 | 0/10 | #6→Sağlık |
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

## Neden böyle oldu?

> **TASLAK:** Sonuçlar çıkınca boşlukları doldur ve cümleleri kendi ifadenle düzelt. Sonuç beklediğimden farklı çıkarsa cümleyi de ona göre değiştir.

1. En düşük doğruluk ____ promptunda (__/10) çıktı. Kategori tanımı olmadığı için model, özellikle iki konuya birden giren başlıklarda (örneğin #__) kendi yorumuna göre karar verdi.
2. Ayrıntılı prompta kararsız durumlar için yazdığım kurallar ____ (işe yaradı / yeterince işe yaramadı), doğru sayısı __'dan __'a çıktı.
3. Few-shot örnekleri kuralları somut başlıklarla gösterdiği için model ____ (özellikle #__ ve #__ başlıklarında daha tutarlı karar verdi / belirgin bir fark yaratmadı).
4. Format kuralı doğru sayısını ____, ama formata uyan cevap sayısını __'dan __'a çıkardı. Bu, çıktıyı bir programla okumak için çok önemli.
5. Tekrar testinde temperature 0'da __ cevap, temperature 1'de ise __ cevap değişti. Bu yüzden ölçümü temperature 0 ile yapmak doğru bir seçimdi.
