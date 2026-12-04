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
- Kare 1080x1920, 30 fps. Güvenli alan x 65-960, y 270-1248.
- y 270-352 yalnızca @kagitsahne filigranı (65,282, %80). HUD y 372-454. Altyazı merkez y 1150.
- Panel açıkken karakter küçük çerçevelenir; panel yüzü kapatmaz.
- Altyazı ifade ifade, söylendiği anda; arada 0,3 sn+ duraklama varsa birleştirme.
- Uzun sistem mesajını tek satıra yığma (kayınca panel boş kalır); iki ayrı satır ver.
- Konuşma her an müzik+efektten en az 12 dB yüksek. Miks -15 LUFS.
- Hiçbir sahnede 10 sn'den uzun "yazı okuma" yok. "Önceki bölümde" normal hızda, ~9 sn.
- Fragman: ilk kare aydınlık ve aksiyonlu + üstte büyük kanca yazısı, 20-40 sn, kesim cümle ortasına denk gelmez.
- Kapak: "KAYRA" başlığı + kırmızı "BÖLÜM n" etiketi; önemli her şey y 240-1680 içinde.
- Bir yeri düzeltince videonun TAMAMINI yeniden tara; düzeltme başka yeri bozabilir.
- Kontrolün işaretlediği her şüpheyi incele, geçiştirme.
