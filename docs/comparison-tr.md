# İki prototipin karşılaştırması

4 Aralık 2026 güncellemesi. GitHub'daki model ile Gemini prototipinin modelini aynı temizlenmiş eğitim ve test kümelerinde karşılaştırdım. Gemini prototipinden ana uygulamaya alınan en önemli katkı altı ağırlıklı kural. İki kural kümesi de **Test results** ekranında mevcut.

## Aynı veriyle sonuç

İki klasördeki kaynak CSV'nin SHA-256 özeti aynı. Önce birebir ve yakın kopyalar ayıklandı. Her iki model aynı 32.191 eğitim kaydını ve aynı 8.048 test kaydını kullandı. Metin ön işleme ve model ayarları her sürümde kendi tanımına göre uygulandı. Karar ölçütü CG sınıfı için F1. Eşikler karşılaştırmadan önce iki uygulamada bulunan değerler.

| Yöntem | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| Ana repo modeli | 0,926 | 0,898 | **0,912** | 0,973 |
| Gemini modeli | 0,918 | 0,887 | **0,902** | 0,968 |
| Gemini'nin altı ağırlıklı kuralı | 0,662 | 0,361 | **0,467** | 0,635 |
| Teklifteki dört basit kural | 0,176 | 0,017 | **0,031** | 0,473 |

Ana modelin avantajı bu testte yaklaşık **0,96 F1 yüzde puanı**. Fark tek bir veri ayrımında gözlendi. Altı kural 4.004 üretilmiş metnin 1.446'sını yakaladı, dört kural 68'ini yakaladı. Altı kural 738 özgün yorumu da yanlış işaretledi. [Tam sonuçlar](../results/variant-comparison.json) · [Deneyi tekrarlayan kod](../reviewlab/compare_variants.py)

Gemini'nin kendi kayıtlı deneyinde 8.087 test yorumu, 0,9013 model F1 ve 0,4755 kural F1 vardı. O deney yalnızca etikete göre bölünmüştü. Yeniden kurduğumuzda testteki 9 metnin ham biçimi eğitimde de vardı. Gemini'nin temizliğinden sonra bu sayı 12 oldu. Bu sayılar aynı test kayıtlarını kısmen kapsıyor. Yukarıdaki tablonun ortak bölümü kategori ile etiketi birlikte koruyor ve ana temizleme yöntemiyle eşleşen metinleri önceden tekilleştiriyor.

## Tasarım farkları

| Karar | Gemini klasöründeki sürüm | GitHub sürümü |
| --- | --- | --- |
| Metin sınıflandırıcısı | 20.000 özellik, en az 3 belgede görülme, C = 2, lbfgs | 50.000 özellik, en az 2 belgede görülme, C = 4, liblinear. Olumsuzluk sözcükleri korunuyor. |
| Kural tabanı | Tekrar eden sözcük çiftleri, cümle başlangıçları ve kelime çeşitliliği dahil altı ağırlıklı sinyal | Teklifin dört kuralı ve Gemini'nin altı kuralı ayrı ayrı ölçülüyor. Her ikisinin katkıları incelenebiliyor. |
| Canlı gösterim | Eşik sürgüleri, genel katsayılar, kategori ve yıldız filtresi, işaretlenenler çıkarılınca değişen ortalama puan | Test kümesinden seçilen kayıtlar, yanlış pozitif/negatif filtreleri, kategoriye özgü performans ve iki yönde tam sözcük katkısı |
| Güvenilirlik | Örnek seçici bütün veriden örnekliyor. Sürgüler demo tahminini değiştiriyor. Benchmark kayıtlı varsayılan değerleri gösteriyor. | Her gösterim kaydının test kimliği ve kaynak etiketi belli. Veri dosyası yayıncının özetiyle kontrol ediliyor. Tahminler ve ekran geçişleri otomatik sınanıyor. |
| Ders teslimi | README ve ekran iki kişilik. Ağırlık Part E prototipinde. | Tek kişilik A–F planı, akademik kaynak tablosu, ölçümler ve toplantı özeti bulunuyor. |

Gemini'nin yıldız ortalaması ekranı, bir moderasyon kararının görünen puanı nasıl değiştirebileceğini anlatmak için etkili. Hesap, filtrelenen kategorideki bir örneklemin ortalaması. Veri setinde ürün kimliği ya da doğrulanmış memnuniyet ölçümü bulunmadığından, bu değişimi belirli bir ürünün düzeltilmiş puanı olarak yorumlamak mümkün değil.
