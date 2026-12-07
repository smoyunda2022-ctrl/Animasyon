# KAYRA – Bölüm 10: "Ödül Avı"

## Özet
Kayra Kral Sıçan'ın dişini demirciye 60 Eld'e satar (145 → 205). Panoda yeni ilan: Gölge Haydut, ödül 300 Eld.
Gece kuzey yolunda devrik, yanan bir kervan; haydut daldan iner. Yandan, gerçekçi bir kılıç düellosu: Kayra
yaralanır (Can 60 → 34), "Ben... daha ölmedim!" der, karşı saldırıyla kazanır. Maske düşer: haydut eski Kayra'nın
mezarını kazan adamdır ve "O gece mezardan bir şey çıktı" der. Görev tamam: 505/500 Eld, kolye onarılabilir.
Ağaçların arasında Hata Avcısı izliyor. Senk %91.

## Akış (65 sn, teslim 1,1x ≈ 59 sn)
0. Soğuk açılış (0-2 sn): parry anı, "KARŞI SALDIRI / GÖLGE HAYDUT", haydut can çubuğu 40 → 0, S03 sesi.
1. 15 SAAT ÖNCE, demirci (2,0): diş tezgâha, sikkeler; panel SATIŞ "+60 Eld · 145 → 205".
2. Pano (5,2): ARANIYOR ilanı yakın planı, mühür "üç yüz"de; panel YENİ GÖREV.
3. Kayra yakın (9,7) K01; panel KOLYEYİ ONAR 205/500.
4. Gece yolu 23:14 (12,7): devrik yanan kervan, gıcırdayan tekerlek; K02 fısıltı; dalda haydut dev ayın önünde (H01);
   Kayra kılıcı çeker (K03); haydut iner; haydut yakın (H02).
5. Düello (25,2): 3 çarpışma (bıçaklar gerçekten kesişir, `koreo.py` + temas çözücü), kilitlenen kılıçlar ara planı,
   yara (-26), K04 dizüstü yakın, parry ağır çekim + KARŞI SALDIRI (S03), -12, -12, kılıç uçar, KRİTİK -16, haydut düşer.
6. Maske (36,7): K05 kılıç boğazında; maske iner, yara izi + sakal (H03); K06; H04.
7. Ödül (50,0): GÖREV TAMAMLANDI, 505/500 Eld, +300 Eld; kolye parlar.
8. Avcı (53,9): K07 omzunun üstünden bakar; sisli ormanda Hata Avcısı; S05 Senk %92 → %91 (glitch).
9. Bitiş kartı (61,0): "Mezarı kazan adam ne gördü?"

## Replikler
| Kod | Kim | Metin | Duygu |
|-----|-----|-------|-------|
| K01 | Kayra | Bu iş... kolyeyi bitirir. | [determined] |
| K02 | Kayra | Kervan devrilmiş... Burada bir yerde. | [whispering] |
| K03 | Kayra | İn aşağı. Ödülüm sensin. | [cold] |
| K04 | Kayra | Ben... daha ölmedim! | [pained, then shouting] |
| K05 | Kayra | Maskeni çıkar. | [cold] |
| K06 | Kayra | Mezarımı... sen mi kazdın? | [shocked] |
| K07 | Kayra | Biri... beni izliyor. | [quiet, uneasy] |
| S01-S05 | Sistem | Kral Sıçan dişi satıldı. Altmış Eld. / Yeni görev: Gölge Haydut. Ödül: üç yüz Eld. / Karşı saldırı. / Görev tamamlandı. Kolye onarılabilir. / Senkronizasyon: yüzde doksan bir. | [metalik] |
| H01-H04 | Haydut | Gece yolunda tek başına mı, çocuk? / O kılıç seni kurtarmaz! / Sen... ölmüştün! Mezarını ben kazdım! / O gece... mezardan bir şey çıktı. | |

## Teknik
- `haydut.py`: Kayra'nın iskeletli kuklası (kayra3) + renk takası, kukuleta, bez maske (`giy(maske)`), sakal, yara izi.
- `koreo.py`: düello anları + animasyon zamanı (hit-stop, parry ağır çekimi); ses aynı anları kullanır.
- Kılıç: B8'de alınan demir kılıç (`celik_kilic`, paslı değil); haydudunki koyu ve çentikli.
- QA C uyarıları (ses özelliği, incelendi): H01 "başına" (zayıf ş), H03 "Mezarını", "kazdım!" (ötümlü z).

## Bitiş HUD (B11 buradan başlar)
Seviye 3, Can 34/60, Enerji 50/50, 505 Eld, Saldırı 8, SENK %91, SAAT ~23:15. Kayra'nın yanağında kesik (yaralar "yanak").
Görev "Kolyeyi onar" 505/500 → onarılabilir (B11: kolye onarımı -> mezar).
