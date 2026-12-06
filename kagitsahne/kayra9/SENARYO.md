# KAYRA – Bölüm 9: "Mahzen"

## Özet
Değirmen mahzeni. Karanlıkta onlarca kızıl göz: düşman sayısı 12. Kayra yeni Demir Kılıç'la savaşır (arkadan-üstten
oyun kamerası: hedef halkaları, sıçan can çubukları, hasar sayıları "8", düşman sayacı 12/12 → 0/12). Isırıklarla can
50 → 22. Kral Sıçan (boss, 32 can) iki vuruş yer, Kayra'yı yere yapıştırır (POV), can 9. Kılıcı çenesine saplar:
"Kritik vuruş. Hasar: 16." Seviye 3, can 60/60. Görev tamamlandı: +60 Eld (85 → 145), kolye 145/500. Duvarda kazınmış
"K" ve yüzlerce çentik: eski Kayra burada gün saymış. Su birikintisinde yansıma konuşur: "Burası... benim saklandığım
yerdi." – "Kimden saklanıyordun?" – "Ondan saklanıyordum. Şimdi sıra sende." Senkronizasyon %93 → %92.

## Akış (63 sn; teslim 1,1x)
0. Soğuk açılış (0-2): kızıl gözler, "DÜŞMAN: 12 / DEĞİRMEN MAHZENİ"; ses "Düşman sayısı: on iki" + BRAAM.
1. ◀◀ 1 DAKİKA ÖNCE – iniş: arkadan Kayra, gözler yanar; K01 yakın; "Onlarca"da sürü; S01 UYARI paneli; K02 yakın,
   kılıç çekilir; arkadan kılıç hazır.
2. Savaş (12,05-20,65): 11 sıçan, her 0,6 sn kesiş (yay izi, kıvılcım, "8"), 4 ısırık (-6/-8, kızıl flaş).
3. Kral Sıçan: boss çubuğu, 2 vuruş; sıçrar -> POV: dev kafa, kılıç kalkan gibi; K03; kritik saplama, "KRİTİK! 16".
4. Seviye 3: altın ışık + parçacık, "SEVİYE 3 / +10 CAN"; K04 yakın; S04 "Görev tamamlandı / Ödül: 60 Eld", "+60 Eld".
5. Duvar: "K" + 5'li çentik grupları, fener ışığı gezinir.
6. Su: yansıma (dalgalı, mavi), Y01; K06 Kayra yakın; Y02'de yansımanın gözleri kızıl; S05 %93 -> %92.
7. Bitiş kartı: "Eski Kayra kimden saklanıyordu?"

## Ses
Yansıma (Y01, Y02): Kayra'nın kaydı, perde -%6 + yankı + alçak geçiren (voices/ içinde işlenmiş hali).
Panellerde/altyazıda sayılar rakamla: 12, 8, 16, Seviye 3, Can 60, 60 Eld, 85 → 145, 145/500, %92.

## Motor değişiklikleri
`dizi.AYAR`: `seviye_t`, `canmax_t` (seviye atlama), `saat_t` metin döndürebilir (DÜŞMAN 9/12); altyazıda Y satırları.
`b5.kayra_arka(kol_sag=(dirsek, el, açı, arkada))`: arkadan kılıç savurma.

## Replikler
| Kod | Kim | Metin |
|-----|-----|-------|
| K01 | Kayra | Gözler... Bir değil. Onlarca. |
| K02 | Kayra | Gelin bakalım. Bu kılıç paslı değil. |
| K03 | Kayra | Çekil... üstümden! |
| K04 | Kayra | Yaşıyorum... Hâlâ yaşıyorum. |
| K05 | Kayra | Bir K... ve yüzlerce çentik. Biri burada gün saymış. |
| K06 | Kayra | Kimden saklanıyordun? |
| S01 | Sistem | Uyarı: Düşman sayısı: on iki. |
| S02 | Sistem | Kritik vuruş. Hasar: on altı. |
| S03 | Sistem | Seviye atladın. Seviye üç. Can: altmış. |
| S04 | Sistem | Görev tamamlandı. Ödül: altmış Eld. |
| S05 | Sistem | Senkronizasyon: yüzde doksan iki. |
| Y01 | Yansıma | Burası... benim saklandığım yerdi. |
| Y02 | Yansıma | Ondan saklanıyordum. Şimdi sıra sende. |
