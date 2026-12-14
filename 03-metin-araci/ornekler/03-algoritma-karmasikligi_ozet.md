# Algoritma Karmaşıklığı ve Big-O Notasyonu

**Anahtar kavramlar:** Big-O, Zaman karmaşıklığı, Alan karmaşıklığı, En kötü durum, Baskın terim

## Temel Kurallar ve Ölçüm

- **Zaman karmaşıklığı** işlem sayısının girdi büyüklüğüne göre artışını gösterir.
- **Big-O** notasyonu üst sınır ve en kötü durum için kullanılır.
- Hesaplamada **sabitler atılır** ve baskın terim kalır.
- İç içe döngüler **çarpılır**, art arda olanlar toplanır.

## Sık Görülen Karmaşıklıklar

- **O(1)** sabit zamanlıdır ve indeksle eleman okumayı sağlar.
- **O(log n)** logaritmik olup ikili arama için sıralı dizi ister.
- **O(n²)** karesel büyümedir ve bubble sort gibi algoritmalarda görülür.
- **O(2ⁿ)** üstel büyümedir ve fibonacci hesabında yavaştır.

## Önemli Sınav Notları

- **Hocanın uyarısı:** Küçük n değerlerinde sabitler etkilidir, büyüme hızı büyük veride belirleyicidir.
- 1 milyon elemanda **ikili arama** en fazla ~20 adımda biter.
- **Merge sort** algoritması O(n) ek bellek kullanır.

<!-- kaynak: 03-algoritma-karmasikligi.txt · model: gemini-3.5-flash-lite · temperature: 0 -->
