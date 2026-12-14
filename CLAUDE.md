# ScamShield TR

Türkçe SMS/WhatsApp dolandırıcılık mesajı tespit sistemi. Manisa Celal Bayar Üniversitesi, Sosyal Sorumluluk dersi projesi.
Depo: github.com/SametYerseven/scamshield-tr (takım lideri Samet). Çalışılan branch: `talha`, main'e Pull Request ile girer.

Hedef mimari: Web arayüzü + Telegram botu → FastAPI → metin modeli + link analizi (USOM, PhishTank, XGBoost) → sade Türkçe açıklama.
Takvim: 11. hafta BERTurk, link modeli, API · 12 açıklama, arayüz bağlantısı · 13 bot, yayına alma · 14 kullanıcı testi · 15 final.

## Çalışma kuralları

- Kullanıcıyla Türkçe konuş. Commit mesajları kısa ve Türkçe; **Co-Authored-By / Claude imzası ekleme**.
- **Kullanıcı onay vermeden push yapma.** Yeni bir adıma geçmeden önce sor.
- `data/`, `modeller/`, `ciktilar/` repoya girmez (.gitignore). Veri lisanssız (TSC) ve kişisel bilgi içerebilir (KVKK).
  İstisna: `data/ham/` (sentetik, internet, gercek) ekip için repoda (kullanıcı kararı, 14.12.2026). Depo herkese açık:
  `data/ham/gercek/` dosyalarına eklenen mesajlar push'tan önce elle maskelenmiş olmalı; değilse kullanıcıyı uyar.
  İstisna: `modeller/dolandiricilik_lr.joblib` Render'a gitsin diye repoda (kullanıcı kararı, 14.12.2026). Yeniden eğitilirse commit'lenmeli; `requirements.txt`'teki scikit-learn/numpy/scipy/joblib sürümleri modeli kaydeden sürümlerle aynı tutulmalı.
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
| `src/link/link_analizi.py` | `linkleri_bul(metin)`, `link_analiz(link)`: USOM, resmi adres, marka taklidi, bahis, riskli uzantı, XGBoost → risk + Türkçe sebepler. Linklere girilmez |
| `src/link/listeleri_indir.py` | `usom` (siberguvenlik.gov.tr/api, ~490 bin alan adı), `tranco` → `data/link/` |
| `notebooks/05_link_modeli.ipynb` | XGBoost link modeli (kayıtlı alan adı özellikleri), zamana göre test |
| `notebooks/04_berturk_modeli.ipynb` | BERTurk ince ayar (Colab T4), TF-IDF ile aynı testte karşılaştırma |
| `src/model/metin_modeli.py` | 03 notebook'taki modelin betik hali: `egit` (data/egitim.csv -> modeller/dolandiricilik_lr.joblib), `olasilik(metin)` (önce `maskele`, sonra `temizle`), `isaret_eden_kelimeler` |
| `src/api/analiz.py` | `analiz_et(metin)`: metin modeli + tür + link -> karar (tehlikeli/şüpheli/güvenli) + şablonla Türkçe açıklama. Tehlikeli: yüksek riskli link ya da olasılık ≥ 0,7; şüpheli: olasılık ≥ eşik ya da şüpheli link |
| `src/api/main.py` | FastAPI: `POST /api/analiz`, `GET /api/saglik`, `/` web arayüzü |
| `web/index.html` | Tek sayfalık web arayüzü (büyük yazı, yaşlı kullanıcılar için sade) |
| `src/bot/telegram_bot.py` | Telegram botu (long polling, token `TELEGRAM_TOKEN` ortam değişkeninden), `analiz_et`'i doğrudan çağırır |
| `tests/test_api.py` | `python -m pytest tests`; model yoksa modele bağlı testler atlanır |

Komutlar (proje kökünden): `python src/veri/veri_seti.py ekle && python src/veri/veri_seti.py kontrol && python src/veri/veri_seti.py bol`
Sonra: `python src/model/metin_modeli.py egit` · `uvicorn src.api.main:app --reload` · `python src/bot/telegram_bot.py`
Sıfırdan kurmak için önce `data/mesajlar.csv` silinir (`ekle` mevcut dosyaya ekler).

## Veri seti

- Türler: `kargo`, `banka`, `resmi_kurum`, `odul`, `yatirim_is`, `diger` (dolandırıcılık) · `normal`, `reklam` (değil)
- Kaynaklar: `gercek` (ekip, `data/ham/gercek/<tur>.txt`), `internet` (Şikâyetvar vb. alıntılar, `data/ham/internet/`),
  `tsc` (`data/TurkishSMSCollection.csv`, betikteki `TSC_KURALLAR` ile etiketlenir), `sentetik` (`data/ham/sentetik/`, Claude yazdı)
- Ham dosya biçimi: mesajlar `---` satırıyla ayrılır, `#` satırları yorum.
- Maskeler: LINKX, TELEFONX, IBANX, KARTX, TCKNX, KODX, EPOSTAX, DOSYANOX, PLAKAX, NUMARAX, ISIMX, ADRESX. Alan adları `alan_adi` sütununda `[.]` ile.
- Ayrım: sentetik yalnızca eğitimde (yarısı Türkçe karaktersiz yazıma çevrilir); test = tüm gerçek dolandırıcılıklar + TSC normal/reklamın %20'si.
- Durum (12.12.2026): 5.511 mesaj; eğitim 4.547 (697 dolandırıcılık), test 964 (53 dolandırıcılık). `gercek` henüz boş.
- Yasa dışı bahis reklamları dolandırıcılık (`diger`) sayılır (kullanıcı kararı).

## Son sonuçlar (03 notebook, sabit eşik 0,3)

- Eşik 0,3, ilk test sonuçları görüldükten sonra seçildi; raporda belirtilmeli.
- Test: precision %65, recall %79 (42/53), F1 %71, AUC 0,93. Eski TSC modeli reklamların %100'üne alarm veriyor (F1 %14).
- Recall internet %88, TSC %70. Yanlış alarm: normal %1 (4), reklam %4 (19, çoğu "hesabınızı kontrol edin" gibi oltalamaya benzeyen reklamlar).
- Kaçanlar: eski bahis/viagra spam'leri, kısa linksiz mesajlar ("e-tebligat süresi sona ermiştir").
- Tür kuralları gerçek mesajlarda %70 doğru; resmi_kurum mesajlarının 7'si "diger" çıkıyor.

## BERTurk sonucu (04 notebook, 3 epoch, eşik 0,3)

- Test: recall %47 (25/53), precision %71, F1 %57, AUC 0,95; TF-IDF aynı testte recall %79, F1 %71, AUC 0,98.
- BERTurk olasılıkları uçlarda (0 ya da 1); eşiği düşürmek yakalamayı artırmıyor. Eski bahis/viagra spam'lerini (TSC, %19) kaçırıyor.
- Kısa resmi mesajlarda ("e-tebligat süresi") daha iyi; yanlış alarmı daha az (normal %0, reklam %2).
- İki modelin ortalaması TF-IDF'ten kötü (eşik 0,3'te recall %72). Şimdilik ana model TF-IDF.

## Link analizi (05 notebook)

- PhishTank kullanılamıyor (2020'den beri yeni kayıt kapalı, indirme 403). Yerine USOM API'si; eski url-list.txt kaldırılmış.
- Zararlı: USOM oltalama (PH) alan adları; güvenli: Tranco (.tr + 150 bin rastgele). Test: 1.10.2026 sonrası USOM kayıtları.
- Model yalnızca kayıtlı alan adına bakar (alt alan adı özellikleri reklam linklerinde yanlış alarm yapıyordu).
- XGBoost test: recall %49, güvenli alarm %2, AUC 0,89. Tüm sistem (USOM hariç, yeni adresler): %62 uyarı (%36 yüksek), güvenli %8 uyarı (%2,7 yüksek).
- Gerçek SMS reklam linklerinde "yüksek" %0 (4/1512), "şüpheli" %28 (çoğu bit.ly gibi kısaltıcılar).
- Bahis kuralı, test mesajlarındaki bahis linklerine bakıldıktan sonra eklendi (raporda belirtilmeli).

## Açık işler

1. Tür kuralları: resmi_kurum için "dosyanız", "evrak", "birimimize" gibi kelimeler.
2. ~~FastAPI~~ yapıldı (Ece, `ece` branch): API, açıklama, web arayüzü, Telegram botu, Dockerfile. Gerçek veriyle `egit` çalıştırılıp test edilmeli.
3. Yayına alma: `render.yaml` hazır (site + API + bot webhook, tek ücretsiz servis). Sonra kullanıcı testleri, final raporu.
4. Banka ve yatırım/iş türleri için gerçek mesaj toplanması; gelince test tekrar ölçülmeli.
5. main'e Pull Request.
