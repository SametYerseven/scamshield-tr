# ScamShield TR

Türkçe SMS/WhatsApp dolandırıcılık mesajı tespit sistemi. Manisa Celal Bayar Üniversitesi, Sosyal Sorumluluk dersi projesi.
Depo: github.com/SametYerseven/scamshield-tr (takım lideri Samet). Çalışılan branch: `talha`, main'e Pull Request ile girer.

Hedef mimari: Web arayüzü + Telegram botu → FastAPI → metin modeli + link analizi (USOM, PhishTank, XGBoost) → sade Türkçe açıklama.
Takvim: 11. hafta BERTurk, link modeli, API · 12 açıklama, arayüz bağlantısı · 13 bot, yayına alma · 14 kullanıcı testi · 15 final.

## Çalışma kuralları

- Kullanıcıyla Türkçe konuş. Commit mesajları kısa ve Türkçe; **Co-Authored-By / Claude imzası ekleme**.
- **Kullanıcı onay vermeden push yapma.** Yeni bir adıma geçmeden önce sor.
- `data/`, `modeller/`, `ciktilar/` repoya girmez (.gitignore). Veri lisanssız (TSC) ve kişisel bilgi içerebilir (KVKK).
- Push'tan önce notebook'larda **mesaj metni gösteren çıktıları temizle** (grafik ve tablolar kalabilir).
- `data/ham/gercek/` dosyalarını okuma; kişisel veri içerebilir. Kullanıcı mesajları kendisi ekler, sen betiği çalıştırırsın.
- Test verisine bakarak model/eşik/kural ayarlamaktan kaçın; yaparsan raporda belirtilmesi gerektiğini söyle.
- İndirilen dosyaları (ipynb, csv) çalıştırma, yalnızca oku.

## Dosyalar

| Yol | Ne |
|---|---|
| `src/veri/veri_seti.py` | Veri seti: `ekle` (maskele + tekrarları ele + `data/mesajlar.csv`), `kontrol`, `bol` (`data/egitim.csv`, `data/test.csv`) |
| `src/model/tur_kurallari.py` | `tur_tahmin(metin)`: dolandırıcılık türünü anahtar kelimelerle bulur |
| `docs/veri_rehberi.md` | Türler, kaynaklar, mesaj ekleme adımları, kurallar |
| `notebooks/01_baseline_model.ipynb` | İlk model (Samet), yalnızca TSC spam/normal, Colab için |
| `notebooks/02_veri_analizi.ipynb` | EDA ve bulgular |
| `notebooks/03_dolandiricilik_modeli.ipynb` | TF-IDF + Lojistik Regresyon dolandırıcılık modeli, test, eski/yeni karşılaştırma |

Komutlar (proje kökünden): `python src/veri/veri_seti.py ekle && python src/veri/veri_seti.py kontrol && python src/veri/veri_seti.py bol`
Sıfırdan kurmak için önce `data/mesajlar.csv` silinir (`ekle` mevcut dosyaya ekler).

## Veri seti

- Türler: `kargo`, `banka`, `resmi_kurum`, `odul`, `yatirim_is`, `diger` (dolandırıcılık) · `normal`, `reklam` (değil)
- Kaynaklar: `gercek` (ekip, `data/ham/gercek/<tur>.txt`), `internet` (Şikâyetvar vb. alıntılar, `data/ham/internet/`),
  `tsc` (`data/TurkishSMSCollection.csv`, betikteki `TSC_KURALLAR` ile etiketlenir), `sentetik` (`data/ham/sentetik/`, Claude yazdı)
- Ham dosya biçimi: mesajlar `---` satırıyla ayrılır, `#` satırları yorum.
- Maskeler: LINKX, TELEFONX, IBANX, KARTX, TCKNX, KODX, EPOSTAX, DOSYANOX, PLAKAX, NUMARAX, ISIMX, ADRESX. Alan adları `alan_adi` sütununda `[.]` ile.
- Ayrım: sentetik yalnızca eğitimde (yarısı Türkçe karaktersiz yazıma çevrilir); test = tüm gerçek dolandırıcılıklar + TSC normal/reklamın %20'si.
- Durum (12.12.2026): 5.417 mesaj; eğitim 4.451 (603 dolandırıcılık), test 966 (56 dolandırıcılık). `gercek` henüz boş.

## Son sonuçlar (03 notebook, eşik 0,548)

- Test: precision %89, recall %43 (24/56), F1 %58, AUC 0,93. Eski TSC modeli reklamların %99'una alarm veriyordu (F1 %15).
- Recall internet mesajlarında %69, TSC'de %20 (çoğu eski yasa dışı bahis reklamı).
- Kısa, linksiz gerçek mesajlar kaçıyor. Eşik 0,3'te recall %59 / 7 yanlış alarm; 0,2'de %68 / 13.
- Tür kuralları gerçek mesajlarda %70 doğru; resmi_kurum mesajlarının bir kısmı "diger" çıkıyor.

## Açık işler

1. `TSC_KURALLAR` hatası: `bet\w*\.com` kalıbı "Beta"/"Gumbet" reklamlarını `diger` yapıyor (3 mesaj). Düzeltilecek.
2. Yasa dışı bahis reklamları dolandırıcılık sayılacak mı? Kullanıcı karar verecek.
3. Kısa, linksiz sentetik dolandırıcılık mesajları; eşiğin düşürülmesi; BERTurk (Colab, GPU).
4. Banka ve yatırım/iş türleri için gerçek mesaj toplanması.
