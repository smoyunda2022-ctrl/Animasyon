# Kağıt Sahne – KAYRA projesi kuralları

Kanal: Instagram @kagitsahne. Seri: KAYRA – Ölüm Kalıcıdır. Her akşam 21:00 yeni bölüm.
Kullanıcıyla Türkçe konuş. Tüm çizim, animasyon, müzik ve efektler kodla yapılır;
başka araç veya hazır görsel yok. Seslendirmeyi kullanıcı ElevenLabs'te yapar.

## Çalışma sırası (atlanmaz)
1. Senaryo + replik listesi (kod, kim, metin, [duygu etiketi]) -> kullanıcı onayı.
2. Sesler voices/B{n}_{kod}.mp3 olarak gelir. Say, kopya var mı bak, içerik doğru mu kontrol et.
3. timeline.py -> align.py. Kelime zamanlarını ELLE doğrula (fısıltı, hıçkırık, çığlık olan
   satırlarda otomatik eşleme 1 sn+ kayabiliyor). Sessiz / sesli / s-ş-z-ç-f profiline bak.
4. Render almadan önce en kalabalık anlardan kareleri kontrol et ve kullanıcıya göster.
5. Render -> birleştir -> ses + filigran.
6. qa_ep*.py ÇALIŞTIR + videoyu baştan sona 1 sn arayla tara. Geçmeyen bir şey varsa GÖNDERME.

## Değişmez kurallar
- Süreklilik: replik/plan yazmadan ÖNCE önceki bölümlerin SENARYO.md ve timeline.py'sini oku. Para birimi **Eld**
  (Kayra B4 sonunda 200 Eld aldı; han odası 1 gece = 10 Eld). Seslendirilen sayı panelde rakamla: "Bağ: 1/3", "200 → 190 Eld".
- Kare 1080x1920, 30 fps. Güvenli alan x 65-960, y 270-1248.
- y 270-352 yalnızca @kagitsahne filigranı (65,282, %80). HUD y 372-454. Altyazı merkez y 1150.
- Panel açıkken karakter küçük çerçevelenir; panel yüzü kapatmaz.
- Altyazı ifade ifade, söylendiği anda; arada 0,3 sn+ duraklama varsa birleştirme.
- Uzun sistem mesajını tek satıra yığma (kayınca panel boş kalır); iki ayrı satır ver.
- Konuşma her an müzik+efektten en az 12 dB yüksek. Miks -15 LUFS.
- Hiçbir sahnede 10 sn'den uzun "yazı okuma" yok. "Önceki bölümde" yalnız önceki bölümün EN önemli 1-2 anı, 6-9 sn.
- Soğuk açılış (her bölüm): ilk 2 sn bölümün en şok anı `dizi.soguk_acilis` (yüze yakın `odak`, ağır çekim + büyük RPG
  yazısı + çubuk + tek sistem sesi 0. sn'de, `ses_bolum.sistem_parca`). İLK KARE = Reels önizlemesi: net, flaşsız,
  yazı tam görünür. SİYAH KART YOK: `gecis="beyaz"` + kanca sahnesinde `dizi.geri_sar(im, t, M["hook"], "1 DAKİKA ÖNCE")`.
- Tempo: `AYAR["hiz"]=1.1` -> `son` hem `KAYRA_BN_1x.mp4` (QA bunda: `python3 qa.py render/KAYRA_BN_1x.mp4`) hem
  1,1 kat hızlı teslim `KAYRA_BN.mp4` üretir; fragman parçaları da 1,1 hızlanır.
- Gerçekçilik: yağmurlu sahnede yerde `dizi.yagmur_seki` (halka + taç damlacık), orman katmanlı (2 sıra ağaç, çalı,
  ot, kaya, çamur oluğu, yaprak), sistem "sağa dön" diyorsa ekranda gerçek çatal (`b5.koridor(catal=)`) + savrulma.
  Arkadan yürüyüş/koşu duruş-salınım evreli (`b5.kayra_arka`): topuk kalkar, ağırlık aktarılır, kol bacağa ters.
- İlk 10 sn: B4'te izleyicinin %70'i burada çıktı. Sakin an yok, her 1-2 sn'de kesme (geniş/yakın), ilk replik ~0,15 sn'de.
- Rozet: başta sağ üstte küçük kırmızı "BÖLÜM n" (`AYAR["rozet"]=(t0,t1)`, x 660-960, y 280-340). Filigran satırındaki tek istisna.
- Fragman sonunda "Bu akşam 21:00" YOK (yalnız başlık + @kagitsahne). 10. sn'den sonra yanıp sönen "Bölümün tamamı profilde" bandı (y ~1330).
- Fragman: ilk kare aydınlık ve aksiyonlu + büyük kanca yazısı (soğuk açılış varsa onunki yeter, `fragman_yazi` boş), 15-18 sn (bitiş kartı 2 sn dahil), kesim cümle ortasına denk gelmez.
- Kapak: "KAYRA" başlığı + kırmızı "BÖLÜM n" etiketi; önemli her şey y 240-1680 içinde.
- Bir yeri düzeltince videonun TAMAMINI yeniden tara; düzeltme başka yeri bozabilir.
- Kontrolün işaretlediği her şüpheyi incele, geçiştirme.

## Çatı (Bölüm 4'ten itibaren böyle üretilir)
- Yeni bölüm: `python3 yeni_bolum.py N` -> `kayraN/` (sablon/ kopyası). Elle kopyalama yok.
- Ortak motor `motor/` altında; bölüm klasörü yalnız kendine özgü olanı tutar:
  - `motor/dizi.py`: kare/render hattı, arayüz (HUD, panel, altyazı, filigran), post, kamera,
    v3 karakter çizimi (`kayra_ciz`, `kurt_ciz`), atmosfer, dudak senkronu (`konus`), bitiş kartı.
  - `motor/ses.py`: sentez kütüphanesi (müzik, kurt, adım, kılıç, ortam) + konuşma öncelikli miks.
  - `motor/kayra3.py`, `motor/kurt3.py`: iskeletli karakterler (poz sözlükleri, yürüme/koşu döngüleri).
  - `motor/hacim.py` (hacimli ışık), `motor/atmos.py` (sis, huzme), `motor/sinema.py` (hareket
    bulanıklığı, el kamerası, lens), `motor/dudak.py` (harf -> ağız şekli).
- Bölüm klasörü: `timeline.py` (LINES + akış), `align.py` (MANUAL elle doğrulama), `sahne.py`
  (sahneler + `dizi.SAHNE`), `ses_bolum.py` (ipuçları), `qa.py`, `SENARYO.md`, `voices/`.
- Komutlar (bölüm klasöründe): `python3 timeline.py` -> `python3 align.py` -> `python3 sahne.py still <t>..`
  -> `python3 ses_bolum.py` -> `python3 sahne.py render` -> `python3 sahne.py son` -> `python3 qa.py render/KAYRA_BN.mp4`.
- Motoru değiştirirsen eski bölümleri bozmamaya dikkat: Bölüm 3 (`kayra3/`) kendi `ep3.py`/`sahne3.py`
  dosyalarıyla durur; ses tarafı `motor/ses.py`'yi kullanır.
- Görsel dil (v3): gerçek oranlı iskeletli kuklalar, hacimli ışık + ay karşı ışığı, yaylı saç/kumaş/kuyruk,
  yer gölgesi, alan derinliği (`odak`), hareket bulanıklığı, el kamerası. Yakın planda arka plan bulanık.
- Ses dili: adım/pati sesleri animasyon döngüsüyle senkron (Kayra koşu 0.31 sn, kurt dörtnala 0.42-0.46 sn),
  yaylılar/koro/taiko, orman yankısı. Konuşma >= 12 dB üstte kuralı `ses.miksle` içinde kilitli.
- Tanıtım: `python3 sahne.py kapak` / `fragman` (render+son sonrası; ayar `dizi.AYAR["tanitim"]`).
  Kapak arayüzsüz temiz kareden, fragman cümle ortasında kesmez.
- Canlılık: `kayra_ciz(..., nefes=ritim)` buhar, kılıç parıltısı, `yapraklar`, `kurt_silueti`, `yagmur`,
  yara izleri `AYAR["kayra_yaralar"]`; ses: `nefesler`, `nefes_kes`, `efor`, `hisirti`, `akarsu`.
- Dövüş: kılıç iki elle (`iki_el=1`, arka kol IK ile kabzaya uzanır). Koreografi pozları `kilic_hazir` ->
  `kilic_kaldir` -> `kilic` (kesiş sonu) -> `kilic_bak`; kesişte `kan_sicrat` + `P["kilic_kan"]` + vuruş
  duraklaması (hit-stop, ses gerçek zamanda) + `et_kesik` sesi. Örnek: `kayra3/sahne3.py` `kayra_kilic`, `s_kilic`.
  Kılıç "yumruk" gibi itilmez: bıçak açısı hareket boyunca yay çizmeli.
- Kadraj: altyazı y 1150; konuşan yüz altyazı bandının (y ~1100-1200) üstünde kalır. Karakter ekran kenarına yapışmaz.
- Kurulum: `pip install opencv-python-headless` (hareket bulanıklığı için); gerisi numpy/scipy/pycairo/PIL + ffmpeg.
