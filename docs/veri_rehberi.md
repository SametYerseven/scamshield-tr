# Veri Seti Rehberi

## Türler

Her mesaj tek bir türe girer. Emin olunamayan mesaj eklenmez, ekibe sorulur.

| Tür | Dolandırıcılık mı? | Ne girer? |
|---|---|---|
| `kargo` | Evet | Sahte teslimat, adres güncelleme, gümrük ücreti |
| `banka` | Evet | Hesap blokesi, aidat iadesi, sahte harcama onayı |
| `resmi_kurum` | Evet | Sahte icra, dava, e-Devlet, HGS, vergi, SGK |
| `odul` | Evet | Sahte çekiliş, hediye çeki, hediye internet |
| `yatirim_is` | Evet | Kolay kazanç, kripto, görev karşılığı para, sahte iş |
| `diger` | Evet | "Anne telefonum bozuldu", bahis, kod isteme vb. |
| `normal` | Hayır | Günlük mesajlar **ve gerçek** banka, kargo, kurum bildirimleri |
| `reklam` | Hayır | Gerçek firmaların kampanya mesajları |

Gerçek kargo ve banka bildirimleri özellikle önemli: bunlar olmazsa model "kargo" geçen her mesajı dolandırıcılık sanar.

## Mesaj ekleme

1. Mesajı `data/ham/gercek/<tür>.txt` dosyasına yapıştır. Mesajların arasına yalnızca `---` yazan bir satır koy.
2. İsim ve adresleri elle `ISIMX` ve `ADRESX` yap.
3. `python src/veri/veri_seti.py ekle`, `python src/veri/veri_seti.py kontrol` ve `python src/veri/veri_seti.py bol` çalıştır.
4. `data/mesajlar.csv` içindeki yeni satırları gözle kontrol et.

## Turkish SMS Collection

`data/TurkishSMSCollection.csv` dosyası varsa `ekle` komutu onu da ekler (kaynak: `tsc`).
Normal mesajlar `normal`, spam mesajlar `reklam` olur. Dolandırıcılığa benzeyen spam'ler (yasa dışı bahis, aidat iadesi,
sahte ödül) betikteki `TSC_KURALLAR` ile ilgili türe alınır; ne olduğu belirsiz olanlar eklenmez.

## Eğitim ve test

`python src/veri/veri_seti.py bol` komutu `data/egitim.csv` ve `data/test.csv` dosyalarını oluşturur.

- Eğitim: tüm sentetik mesajlar ve TSC'nin normal/reklam mesajlarının %80'i
- Test: tüm gerçek dolandırıcılık mesajları (`gercek`, `internet`, `tsc`) ve TSC'nin normal/reklam mesajlarının %20'si
- Eğitimdeki sentetik mesajların yarısı Türkçe karaktersiz yazıma çevrilir (gerekçesi `notebooks/02_veri_analizi.ipynb` içinde)

## Kurallar

- Mesaj sahibinden izin al.
- Şüpheli linklere tıklama; yalnızca metni kopyala.
- `data/` klasörü GitHub'a yüklenmez. Ham dosyaları kimseyle paylaşma.
- Dört kaynak var: `gercek` (ekibin topladığı), `internet` (haber ve şikâyet sitelerinde alıntılanan), `tsc` (Turkish SMS Collection), `sentetik` (bizim yazdığımız).
- `sentetik` mesajlar yalnızca eğitimde kullanılır; testte yalnızca gerçek mesajlar var.
- `internet` mesajlarının kaynak linkleri `data/ham/internet/` dosyalarında `#` satırı olarak durur.

## Sütunlar (`data/mesajlar.csv`)

`id`, `metin` (maskeli), `dolandiricilik` (1/0), `tur`, `kaynak` (`gercek`/`internet`/`tsc`/`sentetik`), `alan_adi` (link analizi için; `[.]` ile yazılır)

Maske etiketleri: `LINKX`, `TELEFONX`, `IBANX`, `KARTX`, `TCKNX`, `KODX`, `EPOSTAX`, `DOSYANOX`, `PLAKAX`, `NUMARAX`, `ISIMX`, `ADRESX`
