# İki prototipin karşılaştırması

4 Aralık 2026. Ana uygulamadaki metin modeli ile önceki prototipin modeli aynı eğitim ve test kümelerinde karşılaştırıldı. Önceki prototipteki altı ağırlıklı kural da ana uygulamaya alındı. **Test results** ekranında bunların sonuçları teklifteki dört basit kuralla birlikte görülebilir.

## Aynı veriyle sonuç

İki klasördeki kaynak CSV'nin SHA-256 özeti aynı. Önce birebir ve yakın kopyalar ayıklandı. Her iki model aynı 32.191 eğitim kaydını ve aynı 8.048 test kaydını kullandı. Metin ön işleme ve model ayarları her sürümde kendi tanımına göre uygulandı. Karar ölçütü CG sınıfı için F1. Eşikler karşılaştırmadan önce iki uygulamada bulunan değerler.

| Yöntem | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| Ana model (TF-IDF, en fazla 50.000 özellik) | 0,926 | 0,898 | **0,912** | 0,973 |
| Önceki model (TF-IDF, en fazla 20.000 özellik) | 0,918 | 0,887 | **0,902** | 0,968 |
| Önceki prototipten alınan altı ağırlıklı kural | 0,662 | 0,361 | **0,467** | 0,635 |
| Teklifteki dört basit kural | 0,176 | 0,017 | **0,031** | 0,473 |

Ana modelin avantajı bu testte yaklaşık **0,96 F1 yüzde puanı**. Fark tek bir veri ayrımında gözlendi. Altı kural 4.004 üretilmiş metnin 1.446'sını yakaladı, dört kural 68'ini yakaladı. Altı kural 738 özgün yorumu da yanlış işaretledi. [Tam sonuçlar](../results/variant-comparison.json) · [Deneyi tekrarlayan kod](../reviewlab/compare_variants.py)

Önceki prototipin kendi deneyinde 8.087 test yorumu vardı. Modelin F1 skoru 0,9013, altı kuralın F1 skoru 0,4755 idi. O deney veri ayrımında yalnızca sınıf etiketini koruyordu. Testteki 9 yorumun ham metni eğitimde de vardı. Prototipin metin temizleme işlemi uygulandığında 12 test yorumu eğitimdeki metinlerle eşleşiyordu. Bazı kayıtlar iki sayıma da girdi. Yukarıdaki tabloda ise eşleşen metinler ayrımdan önce tekilleştirildi ve hem kategori hem de sınıf oranları korundu.

## Tasarım farkları

| Karar | Önceki prototip | Ana uygulama |
| --- | --- | --- |
| Metin sınıflandırıcısı | 20.000 özellik, en az 3 belgede görülme, C = 2, lbfgs | 50.000 özellik, en az 2 belgede görülme, C = 4, liblinear. Olumsuzluk sözcükleri korunuyor. |
| Kural tabanı | Tekrar eden sözcük çiftleri, cümle başlangıçları ve kelime çeşitliliği dahil altı ağırlıklı sinyal | Teklifteki dört kural ile prototipten alınan altı kural ayrı ayrı ölçülüyor. İki yöntemin çıktısı da incelenebiliyor. |
| Canlı gösterim | Eşik sürgüleri, genel katsayılar, kategori ve yıldız filtresi, işaretlenenler çıkarılınca değişen ortalama puan | Test kümesinden seçilen kayıtlar, yanlış pozitif/negatif filtreleri, kategoriye özgü performans ve iki yönde tam sözcük katkısı |
| Güvenilirlik | Örnek seçici bütün veriden örnekliyor. Sürgüler demo tahminini değiştiriyor. Benchmark kayıtlı varsayılan değerleri gösteriyor. | Her gösterim kaydının test kimliği ve kaynak etiketi belli. Veri dosyası yayıncının özetiyle kontrol ediliyor. Tahminler ve ekran geçişleri otomatik sınanıyor. |
| Ders teslimi | README ve ekran iki kişilik. Ağırlık Part E prototipinde. | Tek kişilik A–F planı, akademik kaynak tablosu, ölçümler ve toplantı özeti bulunuyor. |

Önceki prototipin yıldız ortalaması ekranı, işaretlenen yorumlar çıkarıldığında seçili örneklemin ortalamasının nasıl değiştiğini gösteriyor. Veri setinde ürün kimliği ve doğrulanmış memnuniyet ölçümü bulunmadığından bu değişim tek bir ürünün düzeltilmiş puanı olarak yorumlanamaz.
