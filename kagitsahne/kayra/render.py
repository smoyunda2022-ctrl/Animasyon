import os, sys, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from art import *

FPS = 30
SCENES = [(0, 3.0), (3.0, 6.5), (6.5, 11.0), (11.0, 13.0), (13.0, 15.5)]
TOTAL = 15.5

# ---------- precompute assets ----------
bg = town_background().convert("RGBA")
bg.alpha_composite(npc_layer())
bg = bg.convert("RGB")
BW, BH = bg.size
BLURS = {r: (bg if r == 0 else bg.filter(ImageFilter.GaussianBlur(r))) for r in (0, 6, 14, 26)}
hand_L = draw_hand(mirror=True).rotate(-10, expand=True, resample=Image.BICUBIC)
hand_R = draw_hand().rotate(10, expand=True, resample=Image.BICUBIC)
sword = draw_sword().rotate(-70, expand=True, resample=Image.BICUBIC)
dragon = dragon_silhouette(1.0)
dragon = dragon.filter(ImageFilter.GaussianBlur(3))

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vig = 1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.48) / (H * 0.6)) ** 2, 0, 1) ** 1.4
vig = vig[..., None]
ex = (xx - W / 2) / (W * 0.78)
ey = (yy - H * 0.48)

def smooth(a, b, t):
    if t <= a: return 0.0
    if t >= b: return 1.0
    x = (t - a) / (b - a)
    return x * x * (3 - 2 * x)

def piece(t, keys):
    """linear interpolation over [(time, value), ...]"""
    if t <= keys[0][0]: return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            x = (t - t0) / (t1 - t0)
            x = x * x * (3 - 2 * x)
            return v0 + (v1 - v0) * x
    return keys[-1][1]

def eye_open(t):
    return piece(t, [(1.2, 0), (1.55, 0.32), (1.7, 0.05), (1.8, 0.05), (2.3, 0.7), (2.42, 0.08), (2.55, 0.15), (3.0, 1.15)])

def shake(t):
    s = 0
    for t0, amp, dur in [(10.0, 26, 0.6), (11.7, 34, 1.1), (4.0, 6, 0.25), (8.8, 10, 0.3)]:
        if t0 <= t < t0 + dur:
            s = max(s, amp * (1 - (t - t0) / dur))
    return s

def glitch_amt(t):
    g = 0
    for t0, dur, amp in [(1.75, 0.12, 0.4), (4.0, 0.3, 1.0), (4.6, 0.08, 0.6), (8.75, 0.35, 1.0), (10.0, 0.18, 0.8), (11.0, 0.15, 0.5), (12.85, 0.15, 0.6)]:
        if t0 <= t < t0 + dur:
            g = max(g, amp)
    return g

def apply_glitch(arr, amt, rnd):
    if amt <= 0: return arr
    out = arr.copy()
    for _ in range(int(6 + 14 * amt)):
        y = rnd.randint(0, H - 40)
        h = rnd.randint(6, int(30 + 120 * amt))
        sh = rnd.randint(-int(90 * amt), int(90 * amt))
        out[y:y + h] = np.roll(out[y:y + h], sh, axis=1)
    k = int(14 * amt)
    out[..., 0] = np.roll(out[..., 0], k, axis=1)
    out[..., 2] = np.roll(out[..., 2], -k, axis=1)
    if rnd.random() < 0.5 * amt:
        y = rnd.randint(0, H - 200)
        out[y:y + rnd.randint(20, 120)] = out[y:y + rnd.randint(20, 120)][:1] if False else out[y:y + 1]
    return out

def text_c(d, y, s, f, fill, x=None, w=W):
    bw = d.textlength(s, font=f)
    d.text(((w - bw) / 2 if x is None else x, y), s, font=f, fill=fill)

F_HUD = font(40, True); F_HUDs = font(30, True)
F_PH = font(38, True); F_P = font(44); F_Ps = font(36)
F_BIG = font(92); F_REW = font(110, True); F_REWs = font(40, True)

def typed(s, t, t0, cps=28):
    n = int(max(0, t - t0) * cps)
    return s[:n]

def draw_hud(img, t, rnd):
    a = smooth(4.0, 4.4, t)
    if a <= 0: return
    if 4.0 <= t < 4.35 and rnd.random() < 0.45: return  # flicker on boot
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x0, y0 = 50, 90
    d.rounded_rectangle([x0, y0, x0 + 470, y0 + 190], 18, fill=(6, 14, 30, 150), outline=(90, 200, 255, 200), width=3)
    d.text((x0 + 28, y0 + 22), "KAYRA", font=F_HUD, fill=(230, 245, 255))
    lv = "Sv. 1"
    d.text((x0 + 470 - 28 - d.textlength(lv, font=F_HUD), y0 + 22), lv, font=F_HUD, fill=(255, 214, 90))
    hp = smooth(4.3, 5.0, t)
    # HP
    d.text((x0 + 28, y0 + 84), "CAN", font=F_HUDs, fill=(255, 150, 150))
    d.rounded_rectangle([x0 + 110, y0 + 88, x0 + 440, y0 + 116], 8, fill=(40, 10, 14))
    d.rounded_rectangle([x0 + 110, y0 + 88, x0 + 110 + 330 * 0.35 * hp + 1, y0 + 116], 8, fill=(220, 50, 60))
    d.text((x0 + 300, y0 + 86), f"{int(35 * hp)}/100", font=font(24, True), fill=(255, 230, 230))
    # MP
    d.text((x0 + 28, y0 + 130), "MANA", font=font(24, True), fill=(150, 200, 255))
    d.rounded_rectangle([x0 + 110, y0 + 134, x0 + 440, y0 + 156], 8, fill=(10, 18, 44))
    d.rounded_rectangle([x0 + 110, y0 + 134, x0 + 110 + 330 * 0.1 * hp + 1, y0 + 156], 8, fill=(60, 130, 255))
    # exp text
    d.text((x0 + 28, y0 + 200), "TP 0 / 100   •   Altın: 0", font=font(26, True), fill=(200, 210, 230, 200))
    if a < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)

def draw_panel(img, t):
    if not (6.7 <= t < 11.35): return
    open_ = smooth(6.7, 7.0, t) * (1 - smooth(11.0, 11.35, t))
    red = smooth(8.85, 8.95, t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cy = 900
    hh = 330 * open_
    x0, x1 = 70, W - 70
    if hh < 4: return
    edge = lerpc((90, 210, 255), (255, 60, 70), red)
    fillc = lerpc((8, 30, 70), (70, 6, 14), red)
    # glow
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle([x0 - 6, cy - hh - 6, x1 + 6, cy + hh + 6], 26, outline=edge + (255,), width=14)
    lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))
    d.rounded_rectangle([x0, cy - hh, x1, cy + hh], 22, fill=fillc + (205,), outline=edge + (255,), width=4)
    if open_ < 0.95:
        img.alpha_composite(lay); return
    # header
    d.line([(x0 + 40, cy - 230), (x1 - 40, cy - 230)], fill=edge + (160,), width=2)
    head = "◆  SİSTEM  ◆" if red < 0.5 else "⚠  UYARI  ⚠"
    text_c(d, cy - 290, head, F_PH, edge + (255,))
    white = (235, 245, 255, 255)
    if t < 8.85:
        d.text((x0 + 60, cy - 180), typed("Sisteme hoş geldiniz.", t, 7.0), font=F_P, fill=white)
        d.text((x0 + 60, cy - 100), typed("Oyuncu: Kayra", t, 7.9), font=F_Ps, fill=(170, 220, 255, 255))
        d.text((x0 + 60, cy - 45), typed("Seviye: 1     Sınıf: —", t, 8.25), font=F_Ps, fill=(170, 220, 255, 255))
        d.text((x0 + 60, cy + 10), typed("Yeniden doğma noktası aranıyor...", t, 8.55, 40), font=F_Ps, fill=(170, 220, 255, 255))
    elif t < 10.0:
        d.text((x0 + 60, cy - 180), "Yeniden doğma özelliği", font=F_P, fill=white)
        d.text((x0 + 60, cy - 120), "BULUNAMADI.", font=F_P, fill=(255, 120, 120, 255))
        d.text((x0 + 60, cy - 30), typed("Can sıfırlandığında karakter", t, 9.2, 34), font=F_Ps, fill=(255, 200, 200, 255))
        d.text((x0 + 60, cy + 20), typed("geri getirilemez.", t, 9.2 + 28 / 34, 34), font=F_Ps, fill=(255, 200, 200, 255))
    else:
        pulse = 0.75 + 0.25 * math.sin((t - 10) * 18)
        c = (255, int(70 + 80 * pulse), int(70 + 80 * pulse), 255)
        text_c(d, cy - 120, "BU DÜNYADA", F_BIG, c)
        text_c(d, cy + 0, "ÖLÜM KALICIDIR.", F_BIG, c)
    img.alpha_composite(lay)

def compose(t, rnd):
    # --- camera ---
    s = shake(t)
    sx = math.sin(t * 0.9) * 10 + rnd.uniform(-s, s)
    sy = math.sin(t * 0.7 + 1) * 8 + rnd.uniform(-s, s)
    look_up = 0
    if t < 3.0:  # groggy look around while waking
        sx += math.sin(t * 1.6) * 30
        sy += 20 * (1 - smooth(1.2, 3.0, t))
    look_up = 60 * smooth(11.4, 11.9, t) * (1 - smooth(12.6, 13.0, t))
    ox = int((BW - W) / 2 + sx)
    oy = int((BH - H) / 2 + sy - look_up)
    blur = 0
    if t < 3.0:
        b = 1 - smooth(1.4, 3.0, t)
        blur = 26 if b > 0.75 else 14 if b > 0.4 else 6 if b > 0.12 else 0
    frame = BLURS[blur].crop((ox, oy, ox + W, oy + H)).convert("RGBA")

    # --- dragon in sky ---
    if 11.35 <= t < 12.9:
        p = (t - 11.35) / 1.55
        sc = 0.55 + 0.9 * p
        dw, dh = int(dragon.width * sc), int(dragon.height * sc)
        dimg = dragon.resize((dw, dh), Image.BILINEAR)
        flap = math.sin(t * 9)
        dimg = dimg.resize((dw, max(10, int(dh * (0.88 + 0.12 * flap)))), Image.BILINEAR)
        x = int(-dw * 0.9 + (W + dw * 1.1) * p)
        y = int(260 - 220 * p + look_up * 0.5)
        frame.alpha_composite(dimg, (x, y))

    # --- sword on ground ---
    swy = 1330 + int(sy * 0.3)
    frame.alpha_composite(sword, (170 + int(sx * 0.2), swy))

    # --- hands ---
    rise = smooth(3.0, 3.7, t) * (1 - smooth(6.4, 6.8, t) * 0.55)
    if t > 11.2: rise *= (1 - smooth(11.2, 11.6, t) * 0.7)
    if rise > 0:
        trem = 4 + 6 * smooth(3.2, 4.0, t) - 3 * smooth(6.0, 6.5, t) + 8 * (1 if 10.0 <= t < 11 else 0)
        base_y = H + 40 - int(rise * 640)
        lx = 10 + rnd.uniform(-trem, trem)
        ly = base_y + rnd.uniform(-trem, trem)
        frame.alpha_composite(hand_L, (int(lx), int(ly)))
        reach = smooth(5.2, 6.2, t) * (1 - smooth(6.4, 6.8, t))
        rx = W - hand_R.width - 10 + int(-120 * reach) + rnd.uniform(-trem, trem)
        ry = base_y + int(160 * reach) + rnd.uniform(-trem, trem)
        frame.alpha_composite(hand_R, (int(rx), int(ry)))

    # --- darken behind panel / dragon shadow ---
    arr = np.asarray(frame.convert("RGB")).astype(np.float32)
    dark = 0.45 * smooth(6.7, 7.0, t) * (1 - smooth(11.0, 11.4, t))
    if 11.6 <= t < 12.6:  # shadow sweeps across the street
        q = (t - 11.6) / 1.0
        band = np.exp(-((yy - (-300 + 2600 * q)) / 520) ** 2)[..., None]
        arr *= (1 - 0.7 * band)
    if 10.0 <= t < 11.0:  # red pulse on "ölüm kalıcıdır"
        rp = 0.35 * (1 - (t - 10.0))
        arr[..., 1:] *= (1 - rp)
    arr *= (1 - dark)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")

    draw_hud(img, t, rnd)
    draw_panel(img, t)

    arr = np.asarray(img.convert("RGB")).astype(np.float32) * vig
    # --- eyelids ---
    if t < 3.0:
        o = eye_open(t)
        if o <= 0.001:
            arr[:] = 0
        else:
            bh = H * 0.62 * o
            m = 1 - ex ** 2 - (ey / max(bh, 1)) ** 2
            m = np.clip(m * 4, 0, 1)[..., None]
            arr *= m
    return np.clip(arr, 0, 255).astype(np.uint8)

def rewind_frame(t, rnd):
    # 13.0-14.0: rewind back through the scene, then black + title
    if t < 14.0:
        p = (t - 13.0)
        src = 12.9 - p * 4.5
        arr = compose(max(src, 6.0), rnd).astype(np.float32)
        gray = arr.mean(axis=2, keepdims=True)
        arr = arr * 0.35 + gray * 0.65
        arr *= 0.8
        # VHS tracking bands
        out = arr.copy()
        for _ in range(4):
            y = rnd.randint(0, H - 80)
            out[y:y + 60] = np.roll(out[y:y + 60], rnd.randint(-60, 60), axis=1) + 40
        roll = int((t * 2400) % H)
        out = np.roll(out, roll, axis=0)
        out[(yy.astype(int) % 6) < 2] *= 0.6
        img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        d.text((60, 90), "◀◀  GERİ SAR", font=F_REWs, fill=(240, 240, 240))
        fade = smooth(13.75, 14.0, t)
        return (np.asarray(img).astype(np.float32) * (1 - fade)).astype(np.uint8)
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    g = (120, 255, 170)
    s = typed("12 SAAT ÖNCE", t, 14.2, 14)
    text_c(d, 860, s + ("_" if int(t * 4) % 2 == 0 else " "), F_REW, g)
    if t > 15.0:
        text_c(d, 1010, "Gerçek dünya  •  20:14", F_REWs, (120, 180, 140))
    arr = np.asarray(img).astype(np.float32)
    # glow
    glow = np.asarray(img.filter(ImageFilter.GaussianBlur(18))).astype(np.float32)
    arr = arr + glow * 1.2
    arr[(yy.astype(int) % 4) < 1] *= 0.7
    a = apply_glitch(np.clip(arr, 0, 255).astype(np.uint8), 0.7 if 14.2 <= t < 14.35 else 0, rnd)
    return a

def frame_at(t, rnd):
    if t >= 13.0:
        return rewind_frame(t, rnd)
    a = compose(t, rnd)
    return apply_glitch(a, glitch_amt(t), rnd)

def render_scene(i):
    t0, t1 = SCENES[i]
    out = f"scene{i}.mp4"
    tmp = f"scene{i}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    n0, n1 = round(t0 * FPS), round(t1 * FPS)
    for n in range(n0, n1):
        rnd = random.Random(n * 7919)
        p.stdin.write(frame_at(n / FPS, rnd).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, out)

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]):
            Image.fromarray(frame_at(t, random.Random(1))).save(f"still_{t:.2f}.png")
    else:
        for i in map(int, sys.argv[2:]):
            render_scene(i)
