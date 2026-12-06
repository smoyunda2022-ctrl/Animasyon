# KAYRA – Bölüm 7: "Ayna"

## Özet
B6'nın sabahı. Kayra handaki odada yüzünü yıkar; sistem "Senkronizasyon: %94" der, aynadaki yansıma bir an
geç kıpırdar. Tezgâhta Salim "geçen sefer bıraktığın" sandığı getirir. Kilidin şifresi 87: Kayra'nın eski
seviyesi. İçinde kendi el yazısıyla günlük: "Bunu okuyorsan... ben başaramadım. Mezarlığa git." + yarım harita
(mezarlıkta kırmızı X). Sokakta Umay koşarak gelir: kolye çatlamış, tamiri 500 Eld (Kayra'da 185).
"Umay... mezarlıktaki kim?" – "Seni... kendi ellerimle gömdüm, ağabey." Vitrin camında yansıma durur, kameraya
bakar: Senkronizasyon %93. Para harcanmadı: 185 Eld.

## Akış (70,4 sn; teslim 1,1x = ~64 sn)
0. Soğuk açılış (0-2): vitrin camında duran yansıma, kırmızı göz; "%93 / SENKRONİZASYON DÜŞTÜ",
   çubuk SENK 94 -> 93; ses: "yüzde doksan üç" + BRAAM.
1. ◀◀ BU SABAH – oda (2-9,44): yüz yıkama (su, damla), aynada yansıma 0,3 sn geç; S01 paneli
   "Senkronizasyon: %94" (çubuk "doksan"da belirir); K01 omuz üstü yakın, yansımanın dudakları geç kalır;
   yansıma yakın planı. HUD durum çipi SENK %94.
2. Tezgâh (9,44-15,8): Salim sandığı kucağında getirir, "sandık"ta tezgâha koyar (güm); K02 yakın.
3. Kilit (15,8-24,04): S02 "KİLİTLİ" paneli; K03'te teker 8 ("Seksen") ve 7 ("yedi") döner; Kayra yakın
   "Sv 87 – eski seviye"; S03 klik, kapak açılır, ışık, "✓ KİLİT AÇILDI".
4. Günlük (24,04-32,15): yazı okundukça mürekkeple belirir; "Mezarlığa git." kırmızı, kamera haritadaki X'e;
   K05 yakın (şok); imza "— K.".
5. Sokak (32,15-57,35): Umay koşarak gelir (U01), çatlak kolye ara planı (kızıl nabız), U02 Umay yakın,
   K06 Kayra yakın, S04 "YENİ GÖREV / Kolyeyi onar." + çubuk "185/500 Eld" ("Beş yüz"de belirir),
   harita kaldırılır, K07 + harita ara planı, U03 Umay yakın (gözyaşı), Kayra şok + BRAAM.
6. Vitrin (57,35-63,96): Kayra vitrin önünden yürür, camdaki yansıma "don"da durur; Kayra iki adım daha atar,
   döner; yansıma kameraya döner, gözleri kızıl. S05 paneli %94 -> %93 ("üç"te), HUD SENK %93.
7. Gizem kartı (63,96-70,4): BÖLÜM 7 / ÇÖZÜLMEYEN GİZEMLER: Bilinmeyen varlık neydi? Kızıl Diş nerede?
   Umay neyi saklıyor? Mezarda kim yatıyor? Oyun neden tutarsız? / "Cevaplar... sonraki bölümlerde." /
   "Takip et, kaçırma."

## Replikler
| Kod | Kim | Metin |
|-----|-----|-------|
| K01 | Kayra | Doksan dört mü? İlk gün yüzdü... |
| K02 | Kayra | Benim... sandığım mı? |
| K03 | Kayra | Seksen yedi... Benim eski seviyem. |
| K04 | Kayra | Bunu okuyorsan... ben başaramadım. Mezarlığa git. |
| K05 | Kayra | Bu... benim el yazım. |
| K06 | Kayra | Beş yüz mü? Bende yüz seksen beş var. |
| K07 | Kayra | Umay... mezarlıktaki kim? |
| S01 | Sistem | Senkronizasyon: yüzde doksan dört. |
| S02 | Sistem | Kilit şifresi gerekli. |
| S03 | Sistem | Kilit açıldı. |
| S04 | Sistem | Yeni görev: Kolyeyi onar. Beş yüz Eld. |
| S05 | Sistem | Senkronizasyon: yüzde doksan üç. |
| G01 | Hancı Salim | Günaydın delikanlı! Bu da geçen sefer bıraktığın sandık. |
| U01 | Umay | Ağabey! Kolyen... kırılmış! |
| U02 | Umay | Tamiri beş yüz Eld. Tamir olmadan o seni yine bulur. |
| U03 | Umay | Seni... kendi ellerimle gömdüm, ağabey. |

Altyazıda sayılar rakamla (`dizi.rakamla`, K/G/U satırları): "94 mü?", "87...", "500 mü? Bende 185 var.",
"Tamiri 500 Eld." Panellerde: "%94", "%93", "185/500 Eld", "Sv 87".

## Ses dosyaları
voices/B7_<Kod>.mp3 (ElevenLabs). Umay (U01-U03) rubberband pitch 1.1 + formant kaydırma ile inceltildi
(ham kayıtlar sürüm dışında). K07 ve S02 sonradan ayrı geldi.

## Yeni motor parçaları
`han.KISILER["umay"]` (örgülü sarı saç + kurdele, çil, mavi göz, yeşil elbise + önlük, etek), `_kafa`:
`gozyasi`, `kas_endise`, `orgu_dx`; `_govde`: `etek`. B7 `sahne.py`: kolye_ciz (çatlak), sandik_ciz (rakam
tekerli kilit, açılan kapak), harita_ciz (yarım harita, X), oda_sabah_spr (ayna + lavabo), sokak_spr,
vitrin_spr, yansit() (cam/ayna yansıması maskesi).
