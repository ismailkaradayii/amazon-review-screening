# İki prototipin karşılaştırması

3 Aralık görüşmesi için ana sürüm GitHub deposundaki model. Gemini prototipinden alınan en önemli katkı altı ağırlıklı kural. İki kural kümesi de ana uygulamanın **Benchmark** ekranında mevcut.

## Aynı veriyle sonuç

İki klasördeki kaynak CSV'nin SHA-256 özeti aynı. Ortak deneyde yinelenen metinler ayrıldı. Her iki model aynı 32.291 eğitim kaydını ve aynı 8.073 test kaydını kullandı. Ön işleme ve model ayarları her sürümde kendi tanımına göre uygulandı. CG pozitif sınıf. Eşikler karşılaştırmadan önce iki uygulamada bulunan değerler.

| Yöntem | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| Ana repo modeli | 0,923 | 0,896 | **0,909** | 0,972 |
| Gemini modeli | 0,918 | 0,890 | **0,904** | 0,967 |
| Gemini'nin altı ağırlıklı kuralı | 0,675 | 0,370 | **0,478** | 0,640 |
| Teklifteki dört basit kural | 0,183 | 0,018 | **0,032** | 0,477 |

Ana modelin avantajı bu testte yaklaşık **0,53 F1 yüzde puanı**. İki model birbirine yakın. Altı kural 4.029 üretilmiş metnin 1.492'sini yakaladı, dört kural 71'ini yakaladı. Daha duyarlı olan altı kural 717 orijinal yorumu da işaretledi. [Tam sonuçlar](../results/variant-comparison.json) · [Deneyi tekrarlayan kod](../reviewlab/compare_variants.py)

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
