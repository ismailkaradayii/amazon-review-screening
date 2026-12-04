# Hocanın geri bildirimi ve final için kalan işler

**İsmail Karadayı · Bireysel proje · 4 Aralık 2026**

Hoca tek sayfalık teklifi açık ve uygulanabilir bulmuş. İlk beş kaynağın gerçek, hakemli ve bibliyografik bilgilerinin doğru olduğunu teyit etmiş. Önceliği, **“sahte” etiketinin hangi olguyu ölçtüğünü** açıklamaya veriyor. Aşağıda teklif, 3 Aralık’taki prototip ve 4 Aralık’ta yapılan değişiklikler ayrı değerlendirildi. **Hocanın geri bildiriminde final raporu, kod ve sınıf içi sunum için tarih 10 Aralık 2026.**

## Ne vardı, ne eksikti, ne yaptık?

| Hoca neye bakıyor? | Geri bildirimden önce | 4 Aralık’ta ulaşılan durum ve kanıt |
| --- | --- | --- |
| **3.1 · Veri seti ve lisans** | Teklifte veri adı geçmiyordu. Çalışan projede kaynak CSV, bütünlük kontrolü, lisans ve etiket açıklaması zaten vardı. | [Veri tablosuna](../README.md#research-question-and-data) kaynaktaki ve her aşamadaki OR/CG sayıları ayrı ayrı yazıldı. [OSF’deki Fake Reviews Dataset](https://osf.io/tyue9/) kullanılıyor. Lisansı CC BY 4.0. Canlı Amazon’dan yorum çekilmedi. |
| **3.1 · Etiketin ve araştırma sorusunun sınırı** | Demo özgün metinle üretilmiş metni ayırıyordu. Teklifteki “sahte yorum” ifadesi daha geniş bir iddiaya açıktı. | [A ve E notları](research-notes.md) soruyu GPT-2 ile üretilmiş metinleri ayırma olarak sınırlandırıyor. **OR** veri setindeki özgün Amazon metni. **CG** araştırmacıların GPT-2 ile ürettiği metin. Hiçbiri doğrulanmış satın alma, ücretli yorum veya platform tarafından kaldırılma etiketi sağlamıyor. |
| **3.2 · Kurallar ve “daha iyi” ölçütü** | Dört sabit kural, ağırlıklı altı kural ve hesaplanan F1 vardı. Hangi ölçütün soruyu karara bağladığı yeterince görünür değildi. | [Kurallar ve bütün eşikler](../README.md#rule-baselines) yayımlandı. Ana karşılaştırma aynı test kümesinde **CG sınıfı için F1**. Model eşiği 0,50. Dört kuraldan en az ikisi tetiklenirse CG. Altı kuralın ağırlıklı toplamında eşik 0,45. **Test results** aynı tanımı gösteriyor. |
| **3.3 · Eğitim ve testin ayrılması** | Kategori ve etikete göre tabakalı 80/20 ayrım, sabit tohum 42 ve birebir tekrar temizliği vardı. Küçük sözcük değişiklikleri içeren kopyalar ayıklanmıyordu. | [Yeni temizleme](../reviewlab/deduplicate.py) veri bölünmeden önce 66 birebir ve **125 ek yakın kopyayı** ayıklıyor. Eski ayrımda 30 ayrı test kaydı eğitimle 48 yakın eşleşme oluşturuyordu. Yeni ayrımda belirlenen ölçüte göre eğitim ve test arasında **0 eşleşme** var. [Bağımsız tam veri testi](../tests/test_deduplicate.py) |
| **3.3 · Ortak test ve hata matrisleri** | Üç yöntem aynı kayıtları kullanıyor, sonuçları ve hata matrisleri arayüzde gösteriliyordu. | Temizlikten sonra modeli yeniden eğittik ve sabit kuralları aynı test kayıtlarına uyguladık. **8.048** test yorumu için her yöntemin matrisi, genel ve kategoriye göre skorlar [okunabilir sonuç dosyasında](../results/benchmark.json) ve **Test results** ekranında. |
| **3.4 · Kaynak [2] ile eleştirel tartışma** | Ağ çalışmasına atıf ve eksik kimlik alanları belirtilmişti. Kendi modelimizin neden aynı sonuca varamayacağı kısa kalmıştı. | [F bölümünde](research-notes.md#f--what-can-a-moderator-conclude) yazarın sözcüklerini değiştirebilmesi, ortak yorumcu ağını değiştirmenin maliyeti ve analiz birimi farkı tartışılıyor. [He ve arkadaşları](https://doi.org/10.1073/pnas.2211932119) ürünler arasındaki ağı inceliyor. Biz tek yoruma puan veriyoruz. |
| **3.5 · Yapay zekâ özetleri, alışveriş önerileri ve kaynak [5]** | Amazon’un kendi özellik tanımı ve olası risk senaryosu vardı. Bağımsız çalışma bağlantısı ve bulguların kapsamı eksikti. | [D bölümüne](research-notes.md#d--where-generative-ai-enters-the-shopping-experience) Amazon özetleri üzerine bir çalışma, öneri sistemleriyle ilgili iki hakemli yayın ve bir alışveriş simülasyonu raporu eklendi. [5] insan ve yapay zekâ tarafından yapılan manipülasyonu kendi GPT-2 deneyimizle ilişkilendiriyor. Literatürde hiç çalışılmadığı iddia edilmiyor. Canlı Amazon yapay zekâ özelliklerinde deney yapılmadı. |
| **4 · Teknoloji boyutu (C)** | Toplu eğitim ve tek yorumu puanlama çalışıyordu. Genel bulut ve veri tabanı ifadeleri, moderasyon kararının nasıl izleneceğini anlatmıyordu. | [C bölümü](research-notes.md#c--six-course-lenses) gerçekte saklanan alanları ve kaynak kaydıyla puanın ilişkisini açıklıyor. Model sürümü, inceleme kuyruğu, insan kararı ve itiraz kaydı ayrı bir tasarım önerisi. Üretim ölçeğinde hız veya maliyet ölçmedik. |
| **4 · Açıklanabilirlik** | Kelime ve kelime çiftlerinin işaretli katkıları gösteriliyordu. Katsayı ile o yoruma ait ağırlık tek tek görünmüyordu. | **Inspect → All term contributions** her terim için TF-IDF ağırlığını, öğrenilmiş katsayıyı ve çarpımını gösteriyor. Özgün **#00186** kaydında *great product* katkısı +0,691. Bu sayı modelin kararını açıklıyor. Bir kişinin niyetine veya yorum için para aldığına kanıt sağlamıyor. [Hesap](../reviewlab/model.py) |
| **2 · Kaynakça biçimi** | Teklifte [2] için dergi kısaltması kullanılmıştı, [3] soyadının aksanı ve [4]–[5] satırları için düzeltme istendi. | [Çalışma kaynakçası](research-notes.md#references) tam dergi adları kullanıyor. **P. Hájek** yazımı düzeltildi. [4] ve [5] numaraları ilgili yazarla aynı tablo hücresinde ve satırında. Final PDF’sinde sayfa düzeni ayrıca kontrol edilecek. |

## Deneyden savunabileceğin sonuç

Başlangıçta 20.216 OR ve 20.216 CG vardı. İki içeriksiz kayıt, 66 birebir tekrar ve 125 yakın kopya elenince 40.239 kayıt kaldı. Bunların **32.191’i eğitim, 8.048’i test** için kullanıldı. Yakın kopya ölçütü, temizlenmiş komşu kelime çiftlerinin kesişim sayısının birleşim sayısına oranının en az %80 olması. Aynı anlama gelen ama başka kelimelerle yazılmış her yorumu yakalamaz.

| Yöntem | CG için F1 | Yakalanan CG / 4.004 | Yanlışlıkla CG denilen OR / 4.044 |
| --- | ---: | ---: | ---: |
| TF-IDF + lojistik regresyon | **0,912** | 3.595 | 287 |
| Altı ağırlıklı kural | 0,467 | 1.446 | 738 |
| Dört basit kural | 0,031 | 68 | 319 |

**Hocaya anlatırken** “8.048 yorumun kaynak etiketini önceden biliyordum ama model eğitilirken bu yorumları görmedi. 4.004 üretilmiş yorumun 3.595’ini buldu. 287 özgün yorumu da yanlış işaretledi. Dolayısıyla bu puan, bir yorum hakkında inceleme başlatmak için tartışılabilir. Tek başına satıcıyı suçlamak için yeterli kanıt vermiyor.”

**3 Aralık özeti neden farklı?** O günkü [PDF](../output/pdf/progress-brief.pdf) yalnızca birebir tekrarları ayıklayan sürümün kaydı. Test kümesi değiştiği için eski ve yeni F1 arasındaki farkı performans artışı diye sunma. Finalde bu sayfadaki güncel değerleri kullan.

## Güncel demoyu iki dakikada göster

1. **Data & method** ekranında 40.432 kaynak kaydını, OR/CG tanımlarını ve 8.048 test kaydını göster. “Canlı Amazon’dan veri çekmedim. Akademik veri setinin lisanslı CSV dosyasını kullandım.” **Show examples of near duplicates** altında #00984 ile #16033’ün ortak 4, toplam 5 farklı kelime çifti olduğunu gösterebilirsin.
2. **Test results → All categories** ekranında önce üç yöntemin F1 değerlerini, sonra modelin hata matrisinde 287 ve 409’u göster. “287 özgün metni yanlış işaretledim, 409 üretilmiş metni kaçırdım.”
3. **Inspect → False alarm → All term contributions** yolunu aç. #00186 doğrudan seçilir. “Bu özgün yorum %63,3 ile eşiği geçti. *Great product* ifadeye düşen TF-IDF ağırlığıyla çarpılınca puana +0,691 log-odds katkı yaptı. Aynı ifadeyi gerçek bir müşteri de yazabiliyor.”
4. Zaman varsa **Missed review** seç. #00055 doğrudan açılır. “Kaynak etiketi CG, fakat %46,7 puan 0,50 eşiğinin altında. Bu, hatanın öbür yönü.”

## Repo açıldığında sorulabilecek üç soru

| Soru | Kendi cümlelerinle anlatabilmek için | Nerede görülüyor? |
| --- | --- | --- |
| Model cevabı önceden görmüş olabilir mi? | Eğitim ve testten önce birebir ve yakın kopyaları ayıkladım. Kelime ağırlıklarını yalnızca eğitim verisinden öğrendim. Benzer anlamı farklı kelimelerle anlatan her metni bu yöntemle bulamayabilirim. | [Veri ayrımı](../reviewlab/data.py) ve [eğitim–test örtüşmesi testi](../tests/test_deduplicate.py) |
| #00186 neden önemli? | Kaynak etiketine göre özgün bir Amazon yorumu. Model %63,3 ile üretilmiş tahmini verdi. “Great product” sözü puanı yükseltti. Gerçek bir müşteri de bu ifadeyi yazabilir. | **Inspect → False alarm → All term contributions** |
| 0,912 F1 tam olarak neyi ölçüyor? | İki şeye birlikte bakıyorum. İşaretlediğim yorumların ne kadarı gerçekten GPT-2 metni ve bütün GPT-2 metinlerinin ne kadarını buldum? F1 bu ikisinin harmonik ortalaması. Testteki 4.004 üretilmiş yorumun 3.595’ini buldum. | **Test results** ve [ham sayımlar](../results/benchmark.json) |

## 10 Aralık’a kadar bireysel teslim planı

| Zaman | Yapılacak iş | Bittiğini nasıl anlayacaksın? |
| --- | --- | --- |
| 5–6 Aralık | Makaleleri tam metinden oku. Önce [2], [5], veri makalesi [11] ve özet çalışması [12] ile başla. | Raporunda kullanacağın her makale için kendi notunda etiketin kaynağı, analiz birimi, bulgu, sınırlılık ve ilgili sayfa olsun. Çalışma makalesini hakemli çalışma olarak sayma. |
| 7–8 Aralık | A–F bölümlerini kendi yorumunla **4.000–5.000 kelimelik** rapora dönüştür. **150–200 kelimelik** özet, numaralı tablolar/şekiller ve tutarlı kaynakçayı yerleştir. | Okuyan kişi kendi deneyinin sonucunu, literatürdeki bulguyu ve gelecek için önerdiğin sistemi ayırt edebiliyor. Güncel hata matrisi raporda yer alıyor. |
| 9 Aralık | Sınıfta kullanacağın slaytları bitir. On dakikalık anlatımı ve ardından 5–10 dakikalık soru-cevabı prova et. | İnternetsiz demo açılıyor. #00186 üzerindeki hatayı, iki etiketin anlamını ve kaynak [2] ile bağlantıyı kendi cümlelerinle açıklayabiliyorsun. |
| 10 Aralık | Son rapor PDF’si, çalışan kod ve sınıf içi sunumu teslim yönergesine göre hazırla. Kullanılan yapay zekâ desteğini belirtip bireysel katkı beyanını kendin imzala. | Kaynakça [3]–[5] PDF’de doğru görünüyor, slaytlar son deneyle eşleşiyor ve dosyalar açılıyor. |

[Tek sayfalık yazdırılabilir özet](../output/pdf/geri-bildirim-ozeti.pdf) ve [3 Aralık ayrımındaki eşleşmeleri sayan kod](../reviewlab/audit_progress_split.py) da depoda. Eski ayrımın sayımı proje ortamında `python -m reviewlab.audit_progress_split` komutuyla tekrarlanabilir. Bu liste çalışma planı. Henüz nihai rapor PDF’si veya final sunumu hazırlanmadı. Öğrenci adına okuma, imza ya da teslim tamamlanmış sayılmadı.
