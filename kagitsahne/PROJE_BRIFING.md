# KAYRA – Ölüm Kalıcıdır · Proje Brifingi (devralacak geliştirici / Claude Code için)

> Bu dosyayı ve `CLAUDE.md`'yi baştan sona oku. `CLAUDE.md` bağlayıcı kurallardır; bu dosya tarihçe, mimari ve
> mevcut durumdur. Kullanıcıyla **her zaman Türkçe ve kısa** konuş (genelde telefondan yazar).

## 1. Proje nedir
- Instagram Reels animasyon dizisi, hesap **@kagitsahne**. Seri adı: **KAYRA – Ölüm Kalıcıdır**.
- Tür: isekai / LitRPG. Kayra, oynadığı MMORPG'nin (Eldoria) içine "bilinç aktarımı" ile düşer; ölüm kalıcıdır.
- Her şey **kodla** üretilir: çizim (pycairo kuklaları), animasyon, kamera, arayüz (HUD/panel), müzik ve efektler
  (numpy sentez). Hazır görsel/ses kütüphanesi YOK. Seslendirmeyi kullanıcı ElevenLabs'te yapar, mp3 gönderir.
- Format: 1080x1920, 30 fps, bölüm başına ~70-110 sn. Teslim videosu 1,1x hızlandırılır.
- Kanal durumu (B4-B5 dönemi): ~13 takipçi, video başına ~1400-1500 izlenme, ort. izlenme ~27 sn.
  B4'te izleyicinin %70'i ilk 10 sn'de çıktı -> soğuk açılış + hızlı kesme kuralları bundan doğdu.

## 2. Kullanıcıyla çalışma kuralları (çok önemli)
- Önce konuş, sonra yaz: senaryo/replik **onaylanmadan** kod ya da metin üretme. Replikleri ayrı kopyalanabilir
  kod blokları halinde ver (kod, kim, metin, [duygu etiketi]).
- Kullanıcı **amatör çelişkiden** çok rahatsız olur. Mantık ve sürekliliği sorgula:
  - Para birimi **Eld**. B4 sonunda Kayra 200 Eld aldı ("200 Eld ile 20 gece handa uyurum") -> **1 gece = 10 Eld**.
  - B6: oda 10 + yemek/bira 5 = 15 Eld; 200 -> 185. ("Üstü kalsın" gibi para ile çelişen replik YOK.)
  - Seslendirilen her sayı panelde/altyazıda **rakamla**: "Bağ: 1/3", "200 → 185 Eld", "15 Eld".
- "Bir şey yapıyorsak tam yapmalıyız, tekrar tekrar revize etmemeliyiz." Kotası kısıtlı: **hatalı video gönderme**.
  Render öncesi kalabalık kareleri kontrol et; sonra QA + 1 sn arayla tam tarama.
- Fragman tam **15 sn** (2 sn bitiş kartı dahil) istendi (B6). Genel kural 15-18 sn.
- Branch: `claude/zip-python-setup-f30zcq`'ya commit + push (PR açma). Render çıktıları git dışı (.gitignore).
- huggingface / ağ ortamı değişikliği önerme (faster_whisper modeli proxy'de 403 verdi; hizalama elle yapılır).

## 3. Hikâye (B1-B9) ve sezon planı
| Bölüm | Ad | Özet |
|---|---|---|
| B1 | (Giriş) | "Oyuncu Kayra... hayatını kaybetti." Otobüs/oda geri dönüşü: seviye 87 efsane oyuncu, gece 3'te "bir zindan daha". Eldoria'da seviye 1 uyanır, yeniden doğma noktası yok (ölüm kalıcı). Başlangıç sandığının yerinde **kendi adının yazdığı mezar taşı**. Umay: "Ağabey...? Seni biz gömmüştük!" Kayra: "Benim kız kardeşim yok." Görev: 24 saat hayatta kal. |
| B2 | Kara Orman | Umay 2 kırmızı iksir verir. İlk kurt: 3 hasar, acı gerçek. İksir, kurt yenilir, Seviye 2, Paslı Kılıç. Kızıl Ay başlar (canavarlar 3 kat), onlarca kurt. |
| B3 | Kızıl Diş | Gerçeklik seviyesi yükseltme seçimi (grafik eski -> yeni v3 kukla stili). Sürü, dere, kılıç dövüşü, sürü lideri Kızıl Diş (seviye 9), sudan Umay'ın kolyesi. |
| B4 | Zayıf Nokta | Boss savaşı. Kanama, kolye kalkanı kırılır (can 1, gizleme devre dışı). Sol gözdeki yara = zayıf nokta, kritik x5 = 55 hasar, kırık diş düşer. Sürü kaçar; **bilinmeyen varlık** (Hata Avcısı, seviye: veri yok). Ödül 200 Eld, unvan "Kurdun Hatırladığı". |
| B5 | Son İksir | Soğuk açılış "OYUNCU SİLİNİYOR %87". Son iksir, Hata Avcısı ışınlanır, yağmurda kovalamaca (sistem "Sağa dön", "Eğil"), dere atlama, arayüz çöker, silinme; **Kızıl Diş Avcı'ya saldırır**, ehlileştirme 1/3 başarısız. Kızıl Ay biter, "Yeni görev: Şehre dön", yağmurda şehre yürüyüş. |
| B6 | Kayıt | Gece şehir kapısı, han (13 kişi), 15 Eld ödeme, hancı Salim: "Yine mi sen? Odan hazır, her zamanki gibi." Odada sisteme sorular: Avcı kayıtlı değil, Kızıl Diş yeri bilinmiyor (Bağ: 1/3), kendi kaydı: **"Oyuncu: Kayra. Durum: Silindi."** Mum söner, camdaki yansıma geç kıpırdar ve kameraya bakar. Kart: "Silinen Kayra kimdi?" |
| B7 | Ayna | Sabah, ayna: "Senkronizasyon %94", yansıma geç kalır. Salim eski sandığı getirir; kilit 87 (eski seviye). Kendi el yazısıyla günlük: "Bunu okuyorsan... ben başaramadım. Mezarlığa git." + yarım harita (mezarlıkta X). Umay: kolye çatlak, tamiri 500 Eld (görev: 185/500 Eld). "Umay... mezarlıktaki kim?" – "Seni... kendi ellerimle gömdüm, ağabey." Vitrinde yansıma durur, kameraya bakar: %93. Gizem kartı (5 soru, "Cevaplar... sonraki bölümlerde"). |
| B8 | Demirci | Çarşı, "Kayra'nın bildikleri" kartı. Demirci: Demir Kılıç 100 Eld (Saldırı 8), Çelik 300 Eld (yetmez). 100 Eld öder (185 → 85), Saldırı 3 → 8. Demirci paslı kılıcın kabzasındaki "K" mührünü tanır: "Geçen kış geldin. Mezarlık için kılıç istedin." Görev panosu: Değirmen mahzeni (60 Eld), kolye 85/500. Mahzen kapısında kılıç çekilir, karanlıkta iki göz. |
| B9 | Mahzen | Değirmen mahzeni: 12 düşman, arkadan-üstten oyun kamerasıyla savaş, Kral Sıçan (boss), POV kritik vuruş 16. Seviye 3 (can 60), +60 Eld (145), kolye 145/500. Duvarda "K" + çentikler (eski Kayra burada saklanmış). Su birikintisinde yansıma: "Ondan saklanıyordum. Şimdi sıra sende." Senk %92. |
| B10 | Ödül Avı | Diş 60 Eld (205). İlan: Gölge Haydut 300 Eld. Gece kuzey yolu, devrik yanan kervan, haydut daldan iner. Yandan gerçekçi düello: Kayra yaralanır (Can 34/60, yanakta kesik), karşı saldırı, haydut düşer. Maske: mezarı kazan adam: "O gece mezardan bir şey çıktı." Görev tamam 505/500, kolye onarılabilir. Ağaçlarda Hata Avcısı, Senk %91. |
| B11 | Boş Mezar | Soğuk açılış boş tabut; geri dönüş "İlk gece": mezardan el çıkar. 500 Eld ile kolye onarıldı (5 Eld kaldı), gizlenme aktif, Avcı onu kaybeder. Haydutla mezarlık, KAYRA mezarı kazılır: tabut boş, kapak içeriden tırmalanmış, izler Kayra'nın tırnakları. "Sen çıktın." Sistem: bu bedende 2 kayıt. El kendiliğinden kalkar, eski Kayra: "Bu beden... benim." Senk %90. |
| B12 | Sağ El | Soğuk açılış: kendi eli kılıcı boğazına dayar. Giriş 3 yazı (yeni izleyici). Sağ el kılıcı kapar, haydudu keser, sol el durdurur, ip kopar, haydut kaçar. Senk %89. Eski Kayra: "Üç gün. Sonra bu beden yine benim", toprağa 3 GÜN. Senk 0 = beden devredilir. El kolyeyi koparıp çukura atar, gizlenme kapandı. Hata Avcısı: "Hedef bulundu." |
| B13 | 3. Gün (SEZON 1 FİNALİ) | Soğuk açılış: suda gülümseyen yansıma, "%1". Avcı saldırır, eski Kayra bedeni dondurur ("Kaçma. O seni silecek... ben de bedenimi alacağım."), Kızıl Diş sisten fırlar, Avcı'yı ısırır, Avcı kaçar (Bağ: 2/3). 1. gün: sağ el bele bağlanır (%60), demirci: "Beş Eld'le kolye olmaz". 2. gün: uykusuz gece, Kızıl Diş nöbette (%30), uyuyakalır. 3. gün: çukurdaki yağmur suyunda kolye; yansıma ayrışır, "Üç gün doldu... yerine geç", Kayra'yı suya çeker. Senk 0: BEDEN DEVREDİLDİ. Şafak: Umay mezara gelir, eski Kayra'ya sarılır ("Ağabey...?" / "Umay... ben döndüm." / "Geri döndün... gerçekten sensin!"). Bizim Kayra suyun içinden yüzeyi yumruklar: "Umay! O ben değilim!" Eski Kayra'nın gözü kızarır, çizmesiyle suya basar. Kart: SEZON 1 SONU / YENİ SEZON YAKINDA. |

Sezon sırrı (B4 planından, bağlayıcı):
- Eldoria'da daha önce bir **Kayra yaşadı ve öldü** (mezar, Umay, hancının tanıması). Bizim Kayra'nın bilinci onun
  yerine geçti (B1 "Kimlik eşleşmesi tamamlandı") -> sistemin gözünde HATA.
- **Hata Avcısı**: hataları silen varlık; kâğıt yırtığı, yüzsüz uzun siluet, dokunduğu şey beyaz kâğıda dönüşür.
- **Kızıl Diş** de bir hata ("oyunda böyle kurt yoktu"); Avcı'ya karşı müttefik adayı, bağ 1/3.
- Umay'ın kolyesi = gizleme tılsımı (B4'te kırıldı). Önceki plan: tamiri **500 Eld** -> B7+ para hedefi (görevler,
  ilanlar, zindan). Avcı ara ara döner. Büyük soru: ilk Kayra nasıl öldü / yansımadaki kim?
- B13 sonu (SEZON 2 buradan başlar): **beden eski Kayra'da** (kızıl göz yalnız anlık), bizim Kayra su/yansıma dünyasında
  (çukurdaki yağmur suyu), kolye suyun dibinde (yansıma tarafında, mavi parlıyor), Senk %0, Kızıl Diş Bağ 2/3,
  Umay eski Kayra'yı gerçek ağabeyi sanıyor, Avcı kaçtı (ölmedi), 5 Eld, Can 34/60, Sv3. Sezon 2: bedeni geri almak.
- B12 sonu HUD (B13 buradan başladı): **Seviye 3, Can 34/60, Enerji 50/50, 5 Eld, Saldırı 8, SENK %89, SAAT ~01:05**, kolye YOK (çukurda), gizlenme kapalı, 3 GÜN geri sayımı, Avcı karşısında.
- B11 sonu HUD (B12 buradan başladı): **Seviye 3, Can 34/60, Enerji 50/50, 5 Eld, Saldırı 8, SENK %90, SAAT ~01:03**, kolye onarıldı (gizlenme aktif).
- B10 sonu HUD (B11 buradan başladı): **Seviye 3, Can 34/60, Enerji 50/50, 505 Eld, Saldırı 8, SENK %91, SAAT ~23:15**.
  Kolye onarılabilir (505/500) -> B11 onarım + mezar. Kayra'nın yanağında kesik (`yaralar=("yanak",)`). Haydut yaşıyor, yerde.
- B9 sonu HUD (B10 buradan başladı): **Seviye 3, Can 60/60, Enerji 50/50, 145 Eld, Saldırı 8, SENK %92, SAAT ~07:59**.
  Görev "Kolyeyi onar" 145/500 Eld. Kızıl Diş ileride bağlanacak (kullanıcı isteği). Yansıma artık konuşuyor.
- B8 sonu HUD (B9 buradan başladı): **Seviye 2, Can 50/50, Enerji 50/50, 85 Eld, Saldırı 8 (Demir Kılıç), SENK %93,
  SAAT ~07:42**. Aktif görevler: "Kolyeyi onar" 85/500 Eld, "Değirmen mahzeni" (ödül 60 Eld). Paslı Kılıç envanterde
  (kabzada eski Kayra'nın "K" mührü). Sezon çatısı: Eldoria gerçek; oyun bir penceredi; B9-10 görev/para + Kızıl Diş 2/3,
  B11 kolye onarılır -> mezar (ilk büyük cevap).
- B7 sonu HUD (B8 buradan başladı): **Seviye 2, Can 50/50, Enerji 50/50, 185 Eld, durum SENK %93, SAAT ~07:13**.
  Aktif görev: "Kolyeyi onar" 185/500 Eld. Envantere eklendi: eski Kayra'nın günlüğü + yarım harita (mezarlık X).
  Senkronizasyon her bölüm düşüyor (%94 -> %93): yansıma (ilk Kayra?) bağımsızlaşıyor.
- B6 sonundaki HUD durumu (B7 buradan başladı): **Seviye 2, Can 50/50, Enerji 50/50, 185 Eld, durum TOK, SAAT ~23:42**,
  handa oda tutulu (1 gece). Envanter: Paslı Kılıç, kırık kolye, Kızıl Diş'in kırık dişi. B4/B5 yara izleri yok
  (`AYAR["kayra_yaralar"]` boş).

## 4. Dizin yapısı
```
kagitsahne/
  CLAUDE.md            bağlayıcı kurallar (oku!)
  PROJE_BRIFING.md     bu dosya
  yeni_bolum.py        python3 yeni_bolum.py N -> kayraN/ (sablon/ kopyası)
  sablon/              bölüm iskeleti
  motor/               ortak motor (B4+)
    dizi.py      kare/render hattı, HUD+panel+altyazı+filigran (ui), post, kamera, flas, glitch, soguk_acilis,
                 geri_sar, yagmur/yagmur_seki, kayra_ciz (v3), kurt_ciz, konus (dudak), bitis_karti, cli,
                 rakamla (altyazıda sayı -> rakam)
    b3.py        HUD çizimi (can, Eld, durum çipleri ÜŞÜME/YORGUN/TOK/KANAMA, sayaç, enerji çubuğu), fontlar
    b5.py        arkadan Kayra (kayra_arka: duruş/salınım yürüyüş-koşu), orman koridoru (catal=), gece tonu, ay
    han.py       (B6) yan profil insan kuklası (14 tip: demirci, avci, kadin1, yasli, asker, tuccar, kadin2, genc,
                 ciftci, buyucu, denizci, ogrenci, kemanci, hanci), eylem döngüleri (yemek, icmek, tokus, ekmek,
                 gul, konus, dinle, keman, sil), masa_grubu, masa/kâse/kupa/mum/bank/tabure, mekânlar
                 (han_ic_spr, kapi_spr, han_dis_spr, oda_spr), ates, avize, toz, mesale, muhafiz, tabela, isik_karart
    kayra3.py    Kayra iskeletli kukla (poz sözlükleri, yuru/kosu, nokta(): el/ağız/baş dünya koordinatı)
    kurt3.py     kurt kuklası; ses.py sentez + konuşma öncelikli miks; tanitim.py kapak/fragman;
    hacim.py atmos.py sinema.py dudak.py kagit.py
  kayra/ kayra2/       B1, B2 (eski, kendi kodları)  kayra3/ B3 (ep3.py/sahne3.py)  kayra4/ kayra5/ kayra6/
```
Bölüm klasörü: `timeline.py` (LINES + akış: say/wait/mark), `align.py` (MANUAL kelime zamanları), `words.py`,
`lips.py`, `sahne.py` (sahneler + `dizi.SAHNE` + `dizi.AYAR`), `ses_bolum.py`, `qa.py`, `SENARYO.md`, `voices/B{n}_*.mp3`.

## 5. Üretim hattı (komutlar, bölüm klasöründe)
```
python3 timeline.py            # gerçek ses sürelerinden işaretler/ipuçları
python3 align.py               # kelime zamanları -> render/words.json (whisper yok: MANUAL ile elle doğrula)
python3 sahne.py still 3.0 14.5 ...   # kontrol/b{n}_*.png  (render öncesi kalabalık kareler!)
python3 ses_bolum.py           # render/audio.wav (~15 sn)
python3 sahne.py render        # render/video.mp4 (4 süreç, 100 karelik parçalar; B6 ~1-1,5 saat)
python3 sahne.py son           # KAYRA_BN_1x.mp4 + 1,1x KAYRA_BN.mp4 (-15 LUFS, filigran)
python3 qa.py render/KAYRA_BN_1x.mp4   # QA (konuşma/müzik farkı, altyazı, kare kontrolü)
python3 sahne.py kapak ; python3 sahne.py fragman
ffmpeg -i render/KAYRA_BN.mp4 -vf scale=720:1280 -c:v libx264 -crf 28 -c:a aac -b:a 128k -movflags +faststart render/KAYRA_BN_hafif.mp4
```
Kurulum: Python 3.11+, `pip install pycairo numpy scipy pillow opencv-python-headless`, ffmpeg.

## 6. Görsel/animasyon dili
- v3 stil: gerçek oranlı iskeletli kuklalar, cel gölgeleme + kenar (ay karşı) ışığı, yaylı saç/kumaş, yer gölgesi,
  bloom + gren + vinyet (`post`), hareket bulanıklığı + el kamerası (`AYAR["sinema"]`), alan derinliği (yakın planda
  arka plan bulanık; `bulanik`/gaussian).
- Kayra: `kayra_ciz(F, x, y, s, P, ifade, agiz, bak, kapali, ters=True->sağa bakar, nokta_isik=..., nefes=...)`.
  (x, y) = **kalça**; baş ~ y-424s (ayakta). Oturma: `OTUR = dict(f_kalca=88, f_diz=90, b_kalca=84, b_diz=88, dy=250)`
  (oturak ~ y+250s). Kolu hedefe götürmek: B6 `sahne.py` içindeki `kol_ik` (K3.nokta ile kaba+ince arama).
  İfade: sakin | sok | korku | kararli; ağız: konus(id, t, "o"/"bagir"/"fisilti") dudak senkronu.
- Işık: iç mekânda Kayra'yı **aşırı parlatma** (B6'da ilk denemede patladı): isik≈(190,138,112), nokta_isik gücü
  ≤0,4, karanlik 0,14-0,2.
- Han kalabalığı (`han.py`): kişi yerel koordinatı oturan için kalça, ayakta için ayak (kalça -300). `kisi_arka`
  (uzak kol+beden+baş) -> masa -> `kisi_on` (yakın kol+eşya). Aynı faz değerli iki "tokus" kişisi kupaları ortada
  çarpıştırır; `eylem("tokus")["tokus_an"]` sesle senkron şıngırtı için kullanılır.
- Arayüz: HUD y 372-454 (can, EN çubuğu, Eld, durum çipi, sayaç ŞEHRE DÖN/SAAT/KIZIL AY), panel `panel_lay`
  kelimeler söylendiği anda belirir (`eslestir`/`yaz`), altyazı y 1150 yalnız K/G satırları, filigran (65,282),
  "BÖLÜM n" rozeti sağ üst. Panel yüzü kapatmaz.
- Her bölüm: 2 sn soğuk açılış (`dizi.soguk_acilis`, ilk kare net + büyük kırmızı yazı + çubuk, `gecis="beyaz"`) ->
  `dizi.geri_sar(..."1 SAAT ÖNCE")`. Siyah kart yok. İlk 10 sn'de 1-2 sn'de bir kesme.

## 7. Ses dili
- `ses.py`: drone, pad, piano_note, braam, sub_drop, riser, shepard, veri_cizirti, glitch_snd, chime, arpeggio,
  clink, crowd, crackle, adimlar (adım döngüsüyle senkron), yagmur_katman, heartbeat, gulp, wood_hit, bell...
- B6 ekledi (ses_bolum.py içinde): keman ezgisi, bodhran, kahkaha, gıcırtı, altın şıngırtısı, tokuşma senkronu.
- Soğuk açılışta tek sistem sesi `sistem_parca(...)` 0,05 sn'de. Konuşma her an fon sesinden ≥12 dB üstte
  (`ses.miksle` kilitli). B6'da miks zarfı `uniform_filter1d` ile hızlandırıldı (eski np.convolve 10 dk sürüyordu).

## 8. Tanıtım
- Kapak: `AYAR["tanitim"]["kapak_t"]` anının arayüzsüz karesi + "KAYRA" + kırmızı "BÖLÜM n" + kanca satırları.
- Fragman: `fragman=[(a, b, "serbest"), ...]` 1x kaynaktan kesilir, 1,1x hızlanır, + 2 sn kart; 10. sn'den sonra
  yanıp sönen "Bölümün tamamı profilde" bandı; "Bu akşam 21:00" YOK. Parçaları cümle sınırında kes.
  B6: 0-2 soğuk açılış + G02/K02 + S01 + yansıma bakışı = 13,0 sn + 2 sn kart = **15,0 sn**.

## 9. Mevcut durum (B13 teslimi, SEZON 1 SONU — dizi bir süre ara)
- B13 "3. Gün": `kayra13/` (SENARYO.md). Yeni: su yansıma dünyası (`su_kare`, `yansima_bindir`: cv2.remap dalga +
  halka vuruşu; yansıma üstteki karakterden ayrı poz/ifade alır), `sirit` (yarım gülüş), `ip_bilek`, gün kartları
  (toprağa çentik), su altı görünüş (`s_cam`: yüzeyin üstü ters/bulanık), Umay kuklası koyulaştırıldı, sezon kartı.
  Sesler: Umay (Pınar) rubberband pitch 1.1 incelti; Y satırları yansıma işlemi; K06 boğuk (camın arkası); ham orj/.

### B12 teslimi
- B12 "Sağ El": `kayra12/` (SENARYO.md). Analiz (B11): 15 sn ort. izlenme, 26 paylaşım, 7 kayıt, 0 takip -> anlatı
  sahnesi (demirci) izleyiciyi kaçırıyor. B12: flashback/anlatı yok, giriş 3 yazı kartı, her 1-2 sn kesme, geri sayım
  (3 GÜN) + bitişte net soru. Yeni: `kayra_P` el kılıç koreografisi, `yatay_bulanik` (whip), toprağa yazı oyma,
  `kirmizi_goz`, `kolye_temiz`, Avcı kameraya atılma.

### B11 teslimi
- B11 "Boş Mezar": `kayra11/` (SENARYO.md). Yeni: geri dönüş sahnesi (sepya + yağmur + şimşek + büyük yazı), gece
  mezarlığı sprite (`mezarlik_spr`: taşlar, kuru ağaç, karga, parmaklık, fener), yukarıdan çukur/tabut perspektifi
  (`kazi_ust`), kapak içi tırnak oyukları, büyük el yakın planı (`el_ciz`), Y01 ses işleme (orj/ içinde ham).
  Lore: eski Kayra'nın ruhu = yansıma; Senk = beden sahipliği; Avcı "tek bedende iki kayıt" hatasını avlar.

### B10 teslimi
- B10 "Ödül Avı": `kayra10/` (SENARYO.md). Yeni: `haydut.py` (Kayra iskeleti üstüne ikinci karakter: renk takası +
  kukuleta/maske/sakal/yara), `koreo.py` (hit-stop + ağır çekim zaman bükme, ses ile ortak), sahne.py temas çözücü
  (`coz`: çarpışmada bıçaklar gerçekten kesişir), `celik_kilic` (demir kılıç), gece yolu + yanan kervan.

### B8 teslimi
- B8 "Demirci": `kayra8/` (SENARYO.md). Yeni: `dizi` altyazıda D satırları; sahne.py çarşı (tente + yürüyen halk),
  demirci dükkânı (örs, çekiç, kıvılcım), kabza "K", görev panosu, değirmen; ses_bolum.py pazar müziği + bağırışlar.

### B7 teslimi
- B7 "Ayna": `kayra7/` (SENARYO.md). Motor: `han.py` Umay kuklası (örgü, çil, gözyaşı, etek), `b3.py` SENK çipleri,
  `dizi.py` altyazıda U satırları. Umay sesi: `rubberband=pitch=1.1:formant=shifted` ile inceltilir.

### B6 teslimi
- B6 "Kayıt" tamamlandı: `kayra6/render/KAYRA_B6.mp4` (1,1x), `_1x`, `_fragman.mp4` (15 sn), `_kapak`, `_hafif`.
- Senaryo: `kayra6/SENARYO.md`. Motor değişiklikleri: `motor/han.py` (yeni), `b3.py` (YORGUN/TOK, enerji çubuğu,
  SAAT altın), `dizi.py` (enerji HUD, rakamla altyazı), `ses.py` (hızlı miks).
- Sıradaki fikirler (B7, kullanıcıyla konuşulacak): sabah handa uyanış, Umay'la yüzleşme ("Seni biz gömmüştük"
  sonrası), kolye tamiri 500 Eld hedefi, ilan panosu görevleri, yansıma/ilk Kayra sırrı, Hata Avcısı'nın şehirde
  iz bırakması, Kızıl Diş bağ 2/3. Kısa bölümler (≈70 sn) tutunmaya daha iyi.

## 10. Bilinen tuzaklar
- whisper yok -> `align.py` MANUAL ile elle kelime zamanı (sessiz/sesli/ş-s profili). Fısıltı/çığlıkta kayar.
- Dosya adları karışabilir (kullanıcı ElevenLabs zaman damgalı dosya yollar): süre, hece tepeleri, sürtünmeli
  ses profiliyle hangi replik olduğunu doğrula.
- Bir yeri düzeltince videonun tamamını yeniden tara. Fragman/kapak `son`dan sonra.
- Render ağır (4 çekirdek): B6 ~2300 kare ≈ 1-1,5 saat. Önce `still` ile kalabalık kareleri kontrol et.
