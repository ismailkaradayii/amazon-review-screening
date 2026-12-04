# 3 Aralık 2026 · İlerleme görüşmesi

> **3 Aralık arşivi.** Bu sayfa ve o günkü PDF eski test kümesini anlatıyor. 4 Aralık'ta yakın kopyalar da ayrımdan önce temizlendi. Final için [güncel sonuçları, demo sırasını ve bireysel teslim planını](feedback-tr.md) kullan.

**Proje sorumlusu İsmail Karadayı.** Görüşmede kullanılacak materyaller [tek sayfalık İngilizce özet](../output/pdf/progress-brief.pdf), [yerel demo](http://127.0.0.1:8501) ve [iki prototipin karşılaştırması](comparison-tr.md).

## Dört dakikalık demo

| Süre | Ekranda | Anlatım |
| --- | --- | --- |
| 0:00–0:35 | **Data & method** | “Amazon yorumlarında dilsel taramanın ne kadar işe yaradığını inceliyorum. Araştırmacıların 40.432 İngilizce yorumuyla başladım. OR özgün Amazon metni, CG ise araştırmacıların GPT-2 ile ürettiği metin. Tekrarları temizledikten sonra 8.073 yorumu test için ayırdım.” |
| 0:35–1:25 | **Inspect**, başlangıç kaydı **#00026** | Bu yorumun kaynak etiketi CG. Model %98,4 puan verirken dört kuraldan yalnızca uç yıldız puanı tetikleniyor. *Easy way* ifadesinin pozitif, *use* sözcüğünün negatif katkısını göster. Katkılar log-odds biriminde toplanıyor. |
| 1:25–2:15 | **Show cases → Model false positive**, **Review ID → #00186** | Duş perdesi hakkında orijinal bir yorum. *Great product* ve *arrived time* modele CG yönünde katkı yapıyor. Puan %63,4. “Eşiği geçmesi, satıcının sahte yorum satın aldığını göstermeye yetmiyor.” |
| 2:15–3:15 | **Benchmark**, **All categories** | Model F1 0,909. Altı ağırlıklı kural 0,478, dört basit kural 0,032. Model 300 orijinal metni yanlış işaretledi, 420 üretilmiş metni kaçırdı. İstersen **Movies and TV** seçip kategoriye özgü F1'in 0,881 olduğunu göster. |
| 3:15–4:00 | **İngilizce özet**, ardından bireysel plan | “Model, bu veri setinde iki kural yönteminden de daha iyi. Son bölümde bu hataların tüketici güveni ve satıcı rekabeti açısından maliyetini tartışacağım.” Hocadan bireysel teslim kapsamı ve son tartışmada hangi iş sonucuna ağırlık verilmesi gerektiği konusunda geri bildirim al. |

**Bilgisayar yeniden başlarsa** proje klasöründeki `start-demo.cmd` dosyasını çift tıkla. Kurulu ortam ve deney paketiyle sunum için internet bağlantısı gerekmiyor. PDF sayfasında da ana sonuç, hata örneği ve sonraki çalışmalar var.

## Hocanın sorabileceği üç soru

- **Kurallar niye zorlandı?** Kısa metin ve aşırı övgü bu veri setinin üretimini iyi ayırmadı. Tekrar ve kelime çeşitliliğini ekleyen altı kural, yakalanan CG sayısını 71'den 1.492'ye çıkardı. Model 3.609'unu yakaladı.
- **%98,4 neyi anlatıyor?** Eğitimdeki iki kaynak sınıfına göre hesaplanan CG skorunu. Tek bir kişinin gerçeği söyleyip söylemediğini veya ödeme alıp almadığını öğrenmek için bağımsız kanıt gerekir.
- **Tek kişilik projede ölçülebilir katkı ne?** Tekrarlanabilir deney, aynı test grubundaki iki kural karşılaştırması, katsayıların tek yorum düzeyinde açıklanması ve yanlış sınıflandırmaların ders kavramlarıyla ilişkilendirilmesi. Kod ve rapor taslağındaki yapay zekâ desteğini açıkla.

## Tek kişilik kapsam

Yüzde, teslim edilebilir işlere verdiğim ağırlıklarla hesaplanan ilerleme tahminidir. Dersin resmî notlandırma yüzdeleri hocayla teyit edilebilir.

| Bölüm | Hazır / kapsam | Hazır olan | Kalan kabul ölçütü |
| --- | ---: | --- | --- |
| A · Platform ve soru | 8 / 8 | Amazon ve etiketlerle gerçekten ölçülebilen araştırma sorusu tanımlandı. | Tamamlandı. |
| B · Literatür | 12 / 15 | On hakemli çalışma yöntem, bulgu ve projedeki kullanımıyla tablolaştırıldı. | Tam metinleri okuyup etiket ve analiz birimlerine göre son sentezi yaz. |
| C · Ders kavramları | 12 / 15 | Altı ders başlığı birincil kaynaklar ve somut örneklerle eşleştirildi. | Nihai metinde rekabet ve tüketici güveni bölümlerini genişlet. |
| D · Güncel eğilim | 8 / 10 | Üretken alışveriş araçları, DSA ve FTC kaynakları işlendi. | Bir belgelenmiş vaka üzerinden düzenleme ve platform etkisini derinleştir. |
| E · Çalışan prototip | 35 / 35 | Lisanslı veri, eğitim, iki kural seti, veri sızıntısı kontrolü, test ölçümleri ve çevrimdışı arayüz hazır. | Tamamlandı. |
| F · Tartışma ve son teslim | 5 / 17 | Gerçek hata örnekleri, veri sınırları, demo ve sonuç özeti hazır. | Eleştirel sonuç, final raporu, slaytlar, bireysel katkı ve yapay zekâ kullanım beyanı. |
| **Toplam** | **80 / 100** | **Görüşmede gösterilebilir ilerleme** | **20 puanlık son çalışma** |

**Görüşmeden sonraki dört bireysel oturum** için yaklaşık 2 saat literatür sentezine, 2 saat platform analizine, 1–2 saat düzenleme vakasına ve 4–5 saat son rapor, sunum provası ve beyanlara ayrıldı. Bunlar çalışma tahminidir. Final tarihi hocanın takvimine göre yerleştirilecek.
