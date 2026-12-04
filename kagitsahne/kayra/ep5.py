"""Episode 1 - cut-out version: shot / reverse-shot editing, lip sync, faces.
Usage: python3 ep5.py still <t> ... | scene <name> ..."""
import os, sys, math, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from timeline import CUES, MARKS, LINES, SCENES, TOTAL
from words import WORDS, reveal, toks, phrase_chunks
import puppet2 as P2
from puppet2 import HYU
import lips
import live
from ep1 import (draw_panel, sys_entries, glitch, eyelids, sstep, with_alpha, fnt, wrap, BLUE, RED, GOLDC, FB, FM, sc_end)

W, H, FPS = 1080, 1920, 30
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
# Instagram Reels safe zone on 1080x1920: top 270, bottom 672, left 65, right 120 -> x 65..960, y 270..1248
SAFE_CX = 512
FACE_UP = 120   # faces sit higher so captions fall under the chin
SYS_PANEL_Y, SYS_PANEL_H, SYS_CAP_Y = 595, 380, 875
WM_BAND = (270, 352)   # reserved for the @kagitsahne watermark: no overlay may enter it
M = lambda n: MARKS[n]
def w0(i, k): return WORDS[i][k][1]
def lend(i): return WORDS[i][-1][2]
def lstart(i): return WORDS[i][0][1]

def L(name):
    return Image.open(f"assets/{name}.png").convert("RGBA")
BG = {n: L(n) for n in ["flat_town", "flat_town_blur", "flat_room", "flat_room_blur", "flat_path", "flat_path_blur"]}
TOMB_CU = L("flat_tomb_cu"); SCREEN = L("flat_screen"); PHONE = L("flat_phone")
# taller copy (ground continued below) so the camera can lift the engraving into the safe zone
TOMB_TALL = Image.new("RGBA", (1080, 2320)); TOMB_TALL.paste(TOMB_CU, (0, 0))
_ground = TOMB_CU.crop((0, 1660, 1080, 1920))  # plain ground only (below the stone and its shadow)
TOMB_TALL.paste(_ground, (0, 1920)); TOMB_TALL.paste(_ground, (0, 2180))
BUS_STRIP = L("flat_bus_strip"); BUS_FG = L("flat_bus_fg")
DRAGON = L("dragon")

def bgview(img, z=1.0, cx=None, cy=None):
    iw, ih = img.size
    cw, ch = W / z, H / z
    cx = iw / 2 if cx is None else cx; cy = ih / 2 if cy is None else cy
    cw, ch = min(cw, iw), min(ch, ih)
    cx = min(max(cx, cw / 2), iw - cw / 2); cy = min(max(cy, ch / 2), ih - ch / 2)
    return img.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))

def place(img, fig, x, y_head, scale, hy=HYU):
    """paste a puppet so its head centre lands at (x, y_head)"""
    img.alpha_composite(fig, (int(x - fig.width / 2), int(y_head - FACE_UP - hy * scale)))

def tint(img, col, a):
    if a <= 0: return img
    return Image.blend(img, Image.new("RGBA", img.size, col + (255,)), a)

# ---------------- captions (storybook style, like the reference) ----------------
_ALL = None
def _chunks():
    global _ALL
    if _ALL is None:
        lst = []
        for i in WORDS:
            if LINES[i][0] in "KNG":
                for txt, a, b in phrase_chunks(i): lst.append([a, b, txt, i])
        lst.sort()
        for k in range(len(lst) - 1): lst[k][1] = min(lst[k][1], lst[k + 1][0])
        _ALL = lst
    return _ALL

def caption(img, t, y=1150):
    for a, b, txt, i in _chunks():
        if not (a <= t < b): continue
        al = sstep(a, a + 0.08, t)
        lay = Image.new("RGBA", (W, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        f = fnt(FI, 50)
        lines = wrap(d, txt, f, 820)
        yy = 130 - (len(lines) - 1) * 32
        for ln in lines:
            d.text((SAFE_CX + 3, yy + 3), ln, font=f, fill=(0, 0, 0, 160), anchor="mm")
            d.text((SAFE_CX, yy), ln, font=f, fill=(255, 255, 255, 255), anchor="mm", stroke_width=3, stroke_fill=(30, 20, 20, 255))
            yy += 64
        if al < 0.999: lay = with_alpha(lay, al)
        img.alpha_composite(lay, (0, int(y - 130)))

# ---------------- character helpers ----------------
def talking(i, t): return i in CUES and CUES[i][0] <= t <= CUES[i][0] + CUES[i][1]

def kayra_fig(t, outfit="tunic", pose="rest", expr="neutral", scale=1.0, speak=None, look=(0, 0), sword=False, tears=False, eyes_closed=0.0, run=0):
    m = None
    if speak and talking(speak, t):
        m = lips.mouth(speak, t, closed=None)
        if m is None: m = None
    b = max(lips.blink(t, 1), eyes_closed)
    return P2.kayra(outfit, pose, expr, m, b, look, scale, sword, tears, run)

def guard_fig(t, scale, expr=None):
    laugh = live.guard_laugh(t) > 0.3
    m = None
    if talking("N01", t) and not laugh:
        mm = lips.mouth("N01", t, closed="flat"); m = None if mm == "flat" else mm
    e = expr or ("laugh" if laugh else "smirk")
    return P2.guard(e, m, round(lips.blink(t, 3) * 2) / 2, scale)

def breathe(t, amp=4): return math.sin(t * 1.8) * amp

# ---------------- shots ----------------
def shot_kayra(t, bg="flat_town_blur", scale=1.35, y_head=860, x=540, z=1.0, outfit="tunic", pose="rest", expr="neutral",
               speak=None, look=(0, 0), sword=False, tears=False, eyes_closed=0.0, push=0.03, t0=0.0, shake=0.0, bgcy=None, light=None):
    zz = z * (1 + push * min(1, max(0, t - t0) / 3))
    img = bgview(BG[bg], 1.0 + (zz - 1) * 0.5, None, bgcy)
    fig = kayra_fig(t, outfit, pose, expr, scale, speak, look, sword, tears, eyes_closed)
    if abs(zz - 1) > 0.002: fig = fig.resize((int(fig.width * zz), int(fig.height * zz)), Image.BILINEAR)
    bob = breathe(t) + (-lips.level(speak, t) * 6 if speak else 0)
    sx = random.uniform(-shake, shake); sy = random.uniform(-shake, shake)
    place(img, fig, x + sx, y_head + bob + sy, scale * zz)
    if light: img = tint(img, light[0], light[1])
    return img

def shot_guard(t, scale=1.25, y_head=820, x=540, t0=0.0):
    img = bgview(BG["flat_town_blur"], 1.05, 700, None)
    lg = live.guard_laugh(t)
    dy = -abs(math.sin(t * 17)) * 14 * lg + math.sin(t * 9) * 4 * live.guard_talk(t)
    zz = 1 + 0.04 * min(1, max(0, t - t0) / 3)
    fig = guard_fig(t, scale)
    if abs(zz - 1) > 0.002: fig = fig.resize((int(fig.width * zz), int(fig.height * zz)), Image.BILINEAR)
    img.alpha_composite(fig, (int(x - fig.width / 2), int(y_head - FACE_UP + dy - 260 * scale * zz)))
    return img

def shot_town_ws(t, kx=540, kexpr="neutral", kpose="rest", speak=None, look=(0, 0), z=1.0, t0=0.0, walk=0.0):
    img = bgview(BG["flat_town"], z * (1 + 0.02 * min(1, max(0, t - t0) / 3)))
    # townsfolk + guard (they stare at the newcomer)
    for k, (vx, sc) in enumerate([(120, 0.34), (300, 0.30), (880, 0.32)]):
        v = P2.villager(k, sc); img.alpha_composite(v, (int(vx - v.width / 2), int(1500 - 1280 * sc + breathe(t + k, 2))))
    g = guard_fig(t, 0.42)
    img.alpha_composite(g, (int(1000 - g.width / 2), int(1500 - 1340 * 0.42)))
    bob = abs(math.sin(t * 7)) * 10 * walk
    fig = kayra_fig(t, "tunic", kpose, kexpr, 0.5, speak, look, sword=(kpose in ("rest", "sword_low")))
    img.alpha_composite(fig, (int(kx - fig.width / 2), int(1530 - 1300 * 0.5 - bob)))
    return img

def shot_ots(t, t0=0.0):
    """over Kayra's shoulder toward the laughing guard"""
    img = bgview(BG["flat_town_blur"], 1.1, 760, None)
    lg = live.guard_laugh(t)
    g = guard_fig(t, 0.8)
    img.alpha_composite(g, (int(720 - g.width / 2), int(560 - abs(math.sin(t * 17)) * 10 * lg)))
    back = P2.kayra_back_view("tunic", 1.5)
    img.alpha_composite(back, (int(200 - back.width / 2), 900))
    return img

def shot_path_ws(t, kayra_back_y=1700, kscale=0.5, t0=0.0, walk=1.0):
    img = bgview(BG["flat_path"], 1.0 + 0.05 * min(1, max(0, t - t0) / 3))
    bob = abs(math.sin(t * 7)) * 12 * walk
    back = P2.kayra_back_view("tunic", kscale)
    img.alpha_composite(back, (int(560 - back.width / 2), int(kayra_back_y - 1300 * kscale - bob)))
    return img

def dragon_pass(img, t, a, dur=1.9, y0=300):
    if not (a <= t < a + dur): return
    p = (t - a) / dur; sc = 0.7 + 0.9 * p
    dw, dh = int(DRAGON.width * sc), int(DRAGON.height * sc * (0.9 + 0.1 * math.sin(t * 9)))
    img.alpha_composite(DRAGON.resize((dw, dh), Image.BILINEAR), (int(-dw + (W + dw) * p), int(y0 - 200 * p)))

def shadow_sweep(arr, t, a, dur=1.3):
    if not (a <= t < a + dur): return arr
    pp = (t - a) / dur
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    band = np.exp(-((yy - (-300 + 2600 * pp)) / 520) ** 2)
    return (arr.astype(np.float32) * (1 - 0.7 * band)).clip(0, 255).astype(np.uint8)

# ---------------- shot list ----------------
def build_shots():
    S = []
    def add(t, fn, **kw): S.append((t, fn, kw))
    # flash-forward + hook
    add(M("ff"), "ff")
    add(M("hook"), "hook")
    # wake: close-up, eyes open, panics
    add(M("wake"), "wake")
    add(lstart("K01") + 1.2, "ws_look")
    # system intro (panel at the bottom, beats at the top, Kayra in between)
    add(M("panel"), "sys", pose="rest", expr="shocked", look=(0, -10))
    add(lstart("S03") - 0.1, "sys", pose="rest", expr="neutral", look=(0, -8), bgcy=1100)
    add(lstart("K02") - 0.12, "sys", pose="rest", expr="shocked", speak="K02", scale=1.6, y_head=900)
    add(lstart("S04") - 0.1, "sys", pose="rest", expr="neutral", look=(-10, -6), scale=1.45, y_head=900)
    add(w0("S04", 4) - 0.1, "sys", pose="look_hands", expr="shocked", look=(0, 10), scale=1.2, y_head=820)
    add(lstart("S05") - 0.1, "sys_ws")
    add(w0("S05", 4) - 0.1, "sys", pose="look_hands", expr="scared", look=(0, 12), scale=1.2, y_head=820)
    add(lstart("K03") - 0.12, "sys", pose="head", expr="scared", speak="K03", scale=1.45, y_head=900)
    add(lstart("S06") - 0.1, "sys", pose="rest", expr="neutral", look=(0, -8), scale=1.2, y_head=880, bgcy=900)
    add(lstart("K04") - 0.12, "sys", pose="shrug", expr="shocked", speak="K04", scale=1.45, y_head=900)
    add(w0("S07", 1) - 0.02, "sys", pose="rest", expr="scared", scale=1.9, y_head=900, shake=10)
    add(lstart("K05") - 0.12, "sys", pose="head", expr="scared", speak="K05", scale=1.55, y_head=900, tears=True)
    add(M("rewind"), "rewind")
    # flashback (inner voice: no lip sync)
    add(M("bus"), "bus")
    add(M("room"), "room_back")
    add(w0("K09", 0) - 0.1, "screen_cu")
    add(w0("K09", 2) - 0.1, "room_face", expr="smug")
    add(lstart("K10") - 0.1, "clock_cu")
    add(lstart("K11") - 0.3, "room_face", expr="tired", yawn=True)
    add(w0("K11", 3) - 0.1, "phone_cu")
    add(lstart("K12") - 0.1, "room_face", expr="tired", sleepy=True)
    add(lstart("S08") - 0.1, "screen_sync")
    add(M("black2"), "black")
    # back in the town
    add(M("town2"), "wake2")
    add(CUES["N01"][0] - 0.1, "guard")
    add(lstart("K13") - 0.12, "k_cu", expr="angry", speak="K13", pose="rest")
    add(lstart("K14") - 0.12, "ots")
    add(lstart("K15") - 0.12, "ws_walk")
    add(lstart("K16") - 0.12, "k_cu", expr="smug", pose="point", speak=None, quest=True)
    add(lstart("K17") - 0.12, "k_cu", expr="smug", pose="fist_up", sword=True, speak=None)
    add(M("run"), "run")
    # the tombstone
    add(M("tomb"), "path_ws")
    add(lstart("K18") + 0.9, "k_cu", expr="shocked", speak="K18", bg="flat_path_blur", pose="rest", breathless=True)
    add(lstart("K19") - 0.12, "k_cu", expr="scared", speak="K19", bg="flat_path_blur", pose="rest")
    add(lstart("K20") - 0.12, "tomb_cu")
    add(M("dragon"), "dragon")
    add(M("quest"), "quest")
    # the girl at the grave
    add(M("umay"), "turn")
    add(M("umay") + 0.8, "umay_ws")
    add(lstart("G01") - 0.15, "umay_cu", expr="whisper", speak="G01")
    add(lstart("K21") - 0.12, "k_cu", expr="shocked", speak="K21", bg="flat_path_blur", pose="rest")
    add(CUES["G02"][0] - 0.05, "umay_cu", expr="cry", speak="G02")
    add(lstart("K22") - 0.15, "k_final")
    add(M("idblack"), "idblack")
    add(M("end"), "end")
    S.sort(key=lambda s: s[0])
    return S
SHOTS = build_shots()

def shot_at(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if s[0] <= t: cur = s
        else: break
    return cur

# ---------------- frame ----------------
TOMB_X, TOMB_Y = 540, 1180

def frame_at(t):
    random.seed(int(t * 1000) + 11)
    rnd = random.Random(int(t * 1000))
    t0, kind, kw = shot_at(t)
    cap_y = 1560
    if kind == "ff":
        cuts = [(0.0, 0.38), (0.38, 0.72), (0.72, 1.05)]
        x = t - M("ff")
        if x < 0.38:
            img = bgview(TOMB_CU, 1.15 + 0.1 * x, 540, 1251); dragon_pass(img, x, 0.0, 0.6, 200)
        elif x < 0.72:
            img = shot_kayra(t, "flat_path_blur", 1.8, 900, expr="shocked", pose="head", look=(0, -12), shake=14)
        elif x < 1.05:
            img = shot_path_ws(M("dragon") + 0.5, kscale=0.5, walk=0); dragon_pass(img, x - 0.72, 0.0, 0.5, 250)
        else:
            return np.zeros((H, W, 3), np.uint8)
        arr = np.asarray(img.convert("RGB")).astype(np.float32) * np.array([1.2, 0.8, 0.8])
        out = np.clip(arr, 0, 255).astype(np.uint8)
        for a, b in cuts:
            if a <= x < a + 0.06: out = np.clip(out.astype(np.int16) + 120, 0, 255).astype(np.uint8)
            if a <= x < a + 0.1: out = glitch(out, 0.5, rnd)
        return out
    if kind == "hook":
        f0 = M("flash")
        img = bgview(TOMB_CU, 1.2 + 0.15 * (t - t0) / 5, 540, 1251)
        lum = 0.1 if t < f0 else 0.35 + 1.3 * math.exp(-(t - f0) * 5) + 0.4 * math.exp(-max(0, t - f0 - 1.6) * 7) * (t > f0 + 1.6)
        arr = np.clip(np.asarray(img.convert("RGB")).astype(np.float32) * lum, 0, 255).astype(np.uint8)
        if t >= M("hook_hit"): arr = np.zeros_like(arr)
        img = Image.fromarray(arr).convert("RGBA")
        if f0 + 0.1 < t < M("hook_hit"):
            draw_panel(img, t, 535, RED, "⚠  SİSTEM  ⚠", [(reveal("S01", t, toks("S01")), (255, 230, 230, 255), 46)], f0 + 0.05, h=260)
        out = np.asarray(img.convert("RGB"))
        if f0 <= t < f0 + 0.12 or M("hook_hit") - 0.1 < t < M("hook_hit"): out = glitch(out, 0.8, rnd)
        return out
    if kind == "wake":
        o = min(1.0, max(0.0, (t - t0 - 0.4) / 1.6))
        flick = 1.0 if (t - t0) > 2.2 else (0.0 if 0.9 < (t - t0) < 1.1 else 1.0)
        closed = 1 - o * flick
        look = (int(14 * math.sin((t - t0) * 2.2)), -4) if t > lstart("K01") else (0, 0)
        img = shot_kayra(t, "flat_town_blur", 1.7, 900, expr="shocked", speak="K01", look=look, eyes_closed=closed, t0=t0)
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "ws_look":
        img = shot_town_ws(t, kexpr="shocked", look=(int(10 * math.sin(t * 2)), 0), speak="K01", t0=t0)
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind in ("sys", "sys_ws"):
        s07b = w0("S07", 1); red_t = w0("S06", 5)
        if kind == "sys":
            img = shot_kayra(t, kw.get("bg", "flat_town_blur"), kw.get("scale", 1.35) * 0.72, 1150, expr=kw.get("expr", "neutral"),
                             pose=kw.get("pose", "rest"), speak=kw.get("speak"), look=kw.get("look", (0, 0)), tears=kw.get("tears", False),
                             t0=t0, shake=kw.get("shake", 0) * max(0, 1 - (t - t0) / 0.8), bgcy=kw.get("bgcy"), sword=(kw.get("pose") == "rest"))
        else:
            img = shot_town_ws(t, kexpr="neutral", kpose="rest", look=(0, -8), t0=t0)
        img = tint(img, (0, 8, 24), 0.18)
        if t >= M("panel"):
            color = RED if t >= red_t else BLUE
            if t < s07b:
                busy = live.beat_active(t) or (live.beat_active(t - 0.7) and live.beat_active(t + 0.7)) or t >= red_t  # no text flash between beats; after BULUNAMADI only the X card and then the big warning
                draw_panel(img, t, SYS_PANEL_Y, color, "⚠  UYARI  ⚠" if t >= red_t else "◆  SİSTEM  ◆", [] if busy else sys_entries(t), M("panel"), M("panel_close"),
                           h=SYS_PANEL_H, entries_fn=None if busy else sys_entries)
            else:
                pulse = 0.75 + 0.25 * math.sin((t - s07b) * 14)
                c = (255, int(80 + 90 * pulse), int(80 + 90 * pulse), 255)
                draw_panel(img, t, SYS_PANEL_Y, RED, "⚠  UYARI  ⚠", [], M("panel"), M("panel_close"), h=SYS_PANEL_H,
                           big=(["BU DÜNYADA", "ÖLÜM" if t >= w0("S07", 3) else "", "KALICIDIR." if t >= w0("S07", 4) else ""], c, 68))
        live.beats(img, t)
        caption(img, t, SYS_CAP_Y)
        arr = np.asarray(img.convert("RGB"))
        if s07b <= t < s07b + 0.8:
            arr = arr.copy(); k = 0.4 * (1 - (t - s07b) / 0.8); arr[..., 1:] = (arr[..., 1:] * (1 - k)).astype(np.uint8)
        for g0, g1, a in [(M("panel"), M("panel") + 0.15, 0.6), (red_t - 0.05, red_t + 0.3, 1.0), (s07b, s07b + 0.2, 0.8)]:
            if g0 <= t < g1: arr = glitch(arr, a, rnd)
        if live.sync_glow(t) > 0 and kw.get("pose") == "look_hands":
            arr = np.asarray(tint(Image.fromarray(arr).convert("RGBA"), (90, 220, 255), 0.12 * live.sync_glow(t)).convert("RGB"))
        return arr
    if kind == "rewind":
        c0 = M("card12")
        if t < c0:
            p = t - t0; src = M("rewind") - 0.05 - p * 9.0
            arr = frame_at(max(src, M("panel") + 0.5)).astype(np.float32)
            g = arr.mean(axis=2, keepdims=True); arr = (arr * 0.35 + g * 0.65) * 0.85
            out = arr.copy()
            for _ in range(5):  # VHS tracking: horizontal tears only, the frame never slides vertically
                y = rnd.randint(0, H - 80); out[y:y + 50] = np.roll(out[y:y + 50], rnd.randint(-70, 70), axis=1) + 35
            out[::6] *= 0.6
            img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); dd = ImageDraw.Draw(img)
            dd.rounded_rectangle([65, 1170, 365, 1236], 10, fill=(0, 0, 0))
            dd.text((85, 1203), "◀◀  GERİ SAR", font=fnt(FB, 40), fill=(240, 240, 240), anchor="lm")
            return (np.asarray(img).astype(np.float32) * (1 - sstep(c0 - 0.25, c0, t))).astype(np.uint8)
        img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
        s = "12 SAAT ÖNCE"; n = int(min(1, (t - c0 - 0.1) / 0.8) * len(s)) if t > c0 + 0.1 else 0
        d.text((W / 2, 900), s[:n] + ("_" if int(t * 4) % 2 == 0 else " "), font=fnt(FM, 110), fill=(120, 255, 170), anchor="mm")
        if t > c0 + 1.0: d.text((W / 2, 1020), "Gerçek dünya  •  17:52", font=fnt(FM, 40), fill=(120, 180, 140), anchor="mm")
        arr = np.asarray(img).astype(np.float32); arr = arr + np.asarray(img.filter(ImageFilter.GaussianBlur(18))).astype(np.float32) * 1.2
        arr = np.clip(arr, 0, 255); arr[::4] *= 0.7
        return (arr * (1 - sstep(M("bus") - 0.3, M("bus"), t))).astype(np.uint8)
    if kind == "bus":
        x = 200 + (t - t0) * 160
        img = Image.new("RGBA", (W, H), (30, 30, 40, 255))
        img.alpha_composite(BUS_STRIP.crop((int(x), 0, int(x) + W, 1100)), (0, 380))
        img.alpha_composite(BUS_FG)
        fig = kayra_fig(t, "hoodie", "rest", "tired", 1.25, None, look=(10, 4), eyes_closed=0.25)
        place(img, fig, 520, 900 + breathe(t, 3) + math.sin(t * 2.3) * 4, 1.25)
        caption(img, t)
        a = sstep(t0, t0 + 0.5, t) * (1 - sstep(M("room") - 0.35, M("room"), t))
        return (np.asarray(img.convert("RGB")).astype(np.float32) * a).astype(np.uint8)
    if kind == "room_back":
        img = bgview(BG["flat_room"], 1.0 + 0.04 * (t - t0) / 3, None, 1200)
        back = P2.kayra_back_view("hoodie", 1.05)
        img.alpha_composite(back, (int(420 - back.width / 2), 1180))
        caption(img, t)
        return (np.asarray(img.convert("RGB")).astype(np.float32) * sstep(t0, t0 + 0.5, t)).astype(np.uint8)
    if kind == "screen_cu":
        img = bgview(SCREEN, 1.0 + 0.08 * (t - t0) / 2, 540, 950); caption(img, t, 690)  # above the on-screen character card
        return np.asarray(img.convert("RGB"))
    if kind == "room_face":
        x = t - t0
        closed = 0.0; tilt_y = 0
        if kw.get("sleepy"):
            closed = min(1.0, 0.35 + 0.5 * sstep(0.0, 1.2, x) - 0.4 * sstep(1.4, 1.6, x) + 0.6 * sstep(1.9, 2.8, x))
            tilt_y = 60 * sstep(1.9, 3.2, x)
        mouth_speaker = "K11" if kw.get("yawn") else None
        img = bgview(BG["flat_room_blur"], 1.1, None, 1000)
        m_expr = kw.get("expr", "tired")
        fig = kayra_fig(t, "hoodie", "rest", m_expr, 1.6, mouth_speaker, look=(0, 6), eyes_closed=closed)
        place(img, fig, 540, 900 + tilt_y + breathe(t, 3), 1.6)
        img = tint(img, (60, 110, 220), 0.16)  # monitor light
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "clock_cu":
        img = Image.new("RGBA", (W, H), (214, 196, 166, 255)); d = ImageDraw.Draw(img)
        for y in range(20, H, 52):
            for xx in range(20 + (y // 52 % 2) * 26, W, 52): d.ellipse([xx - 3, y - 3, xx + 3, y + 3], fill=(198, 180, 150))
        s10, d10 = CUES["K10"]
        p = sstep(s10, s10 + d10 + 0.3, t)
        minutes = (17 * 60 + 52) + p * ((24 + 3) * 60 + 47 - (17 * 60 + 52))
        cx, cy, r = 512, 740, 320   # dial ends at y 1060, the caption sits below it
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(242, 238, 226), outline=(52, 38, 34), width=10)
        for k in range(12):
            a = k / 12 * 2 * math.pi
            d.line([(cx + math.sin(a) * r * 0.78, cy - math.cos(a) * r * 0.78), (cx + math.sin(a) * r * 0.9, cy - math.cos(a) * r * 0.9)], fill=(52, 38, 34), width=10)
        ha = (minutes / 60 % 12) / 12 * 2 * math.pi; ma = (minutes % 60) / 60 * 2 * math.pi
        d.line([(cx, cy), (cx + math.sin(ha) * r * 0.48, cy - math.cos(ha) * r * 0.48)], fill=(40, 30, 28), width=22)
        d.line([(cx, cy), (cx + math.sin(ma) * r * 0.75, cy - math.cos(ma) * r * 0.75)], fill=(40, 30, 28), width=14)
        d.ellipse([cx - 20, cy - 20, cx + 20, cy + 20], fill=(40, 30, 28))
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "phone_cu":
        img = bgview(PHONE, 1.0 + 0.06 * (t - t0) / 2); caption(img, t, 995)  # between the date and the calendar widget
        return np.asarray(img.convert("RGB"))
    if kind == "screen_sync":
        s8, d8 = CUES["S08"]; p = sstep(s8, s8 + d8, t)
        img = bgview(SCREEN, 1.15 + 0.15 * (t - t0) / 3, 540, 960); d = ImageDraw.Draw(img)
        d.rectangle([40, 200, 1040, 1700], fill=(6, 20, 50))  # covers the whole zoomed screen, nothing behind it peeks into the watermark band
        d.text((540, 820), "SENKRONİZASYON", font=fnt(FB, 70), fill=(120, 210, 255), anchor="mm")
        d.text((540, 910), "BAŞLATILIYOR", font=fnt(FB, 70), fill=(120, 210, 255), anchor="mm")
        d.rectangle([200, 1040, 880, 1080], outline=(120, 210, 255), width=4); d.rectangle([206, 1046, 206 + 668 * p, 1074], fill=(120, 210, 255))
        d.text((540, 1150), f"%{int(p * 100)}", font=fnt(FM, 48), fill=(180, 230, 255), anchor="mm")
        arr = np.asarray(img.convert("RGB"))
        if s8 <= t < s8 + 0.25 or M("black2") - 0.2 < t < M("black2"): arr = glitch(arr, 0.8, rnd)
        k = sstep(M("black2") - 0.5, M("black2"), t)
        return (arr.astype(np.float32) * (1 - k)).astype(np.uint8)
    if kind == "black":
        return np.zeros((H, W, 3), np.uint8)
    if kind == "wake2":
        o = sstep(t0, t0 + 0.35, t)
        img = shot_kayra(t, "flat_town_blur", 1.7, 900, expr="shocked", look=(int(12 * math.sin((t - t0) * 3)), -4), eyes_closed=1 - o, t0=t0)
        return np.asarray(img.convert("RGB"))
    if kind == "guard":
        img = shot_guard(t, t0=t0); caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "ots":
        img = shot_ots(t, t0); caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "ws_walk":
        p = (t - t0) / max(0.5, (lstart("K16") - t0))
        img = shot_town_ws(t, kx=380 + 260 * p, kexpr="smug", kpose="rest", t0=t0, walk=1.0)
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "k_cu":
        img = shot_kayra(t, kw.get("bg", "flat_town_blur"), 1.5, 880, expr=kw.get("expr", "neutral"), pose=kw.get("pose", "rest"),
                         speak=kw.get("speak"), sword=kw.get("sword", False), t0=t0,
                         look=(0, 0) if not kw.get("breathless") else (0, 4))
        if kw.get("breathless"):
            pass
        if kw.get("quest"):
            s16 = lstart("K16"); qa = w0("K16", 3)
            if t >= qa - 0.1:
                a = sstep(qa - 0.1, qa + 0.2, t) * (1 - sstep(lend("K16") + 0.6, lend("K16") + 1.0, t))
                lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
                d.rounded_rectangle([150, 20, 930, 180], 20, fill=(20, 16, 8, 200), outline=(255, 214, 90, 255), width=4)
                d.text((540, 70), "YENİ HEDEF", font=fnt(FB, 40), fill=(255, 214, 90, 255), anchor="mm")
                d.text((540, 130), "Kasabanın çıkışındaki sandığı bul", font=fnt(FB, 34), fill=(240, 235, 220, 255), anchor="mm")
                img.alpha_composite(with_alpha(lay, a), (-28, 365))
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "run":
        x = t - t0
        img = bgview(BG["flat_town_blur"], 1.1 + 0.25 * x / 1.6, 648 + math.sin(t * 15) * 10, None)
        d = ImageDraw.Draw(img)
        for k in range(14):  # speed lines
            a = k / 14 * 2 * math.pi + x * 3; r0, r1 = 520, 1000
            d.line([(540 + math.cos(a) * r0, 960 + math.sin(a) * r0 * 1.6), (540 + math.cos(a) * r1, 960 + math.sin(a) * r1 * 1.6)], fill=(255, 255, 255, 90), width=4)
        pose = "run_a" if int(t * 8) % 2 == 0 else "run_b"
        fig = kayra_fig(t, "tunic", pose, "smug", 1.0, run=1 if pose == "run_a" else -1)
        place(img, fig, 540, 760 - abs(math.sin(t * 12.5)) * 30, 1.0)
        arr = np.asarray(img.convert("RGB"))
        return arr
    if kind == "path_ws":
        x = t - t0
        img = shot_path_ws(t, kayra_back_y=2000 - 260 * min(1, x / 2.5), kscale=0.62 - 0.12 * min(1, x / 2.5), t0=t0, walk=1 - sstep(1.6, 2.4, x))
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "tomb_cu":
        x = t - t0
        img = bgview(TOMB_TALL, 1.0 + 0.12 * sstep(0, 3.0, x), 540, 1250)
        caption(img, t, 545)  # in the sky above the stone, never over the engraved name
        return np.asarray(img.convert("RGB"))
    if kind == "dragon":
        x = t - t0
        if x < 0.9:
            img = shot_path_ws(t, kayra_back_y=1740, kscale=0.5, t0=t0, walk=0)
            dragon_pass(img, t, t0, 1.9, 260)
        else:
            img = shot_kayra(t, "flat_path_blur", 1.6, 900, expr="shocked", pose="rest", look=(int(-20 + 40 * (x - 0.9)), -14), t0=t0, shake=16 * max(0, 1 - (x - 0.9) / 1.0))
        arr = shadow_sweep(np.asarray(img.convert("RGB")), t, t0 + 0.3, 1.3)
        if t0 <= t < t0 + 0.15: arr = glitch(arr, 0.6, rnd)
        return arr
    if kind == "quest":
        img = shot_kayra(t, "flat_path_blur", 1.05, 1170, expr="scared", pose="rest", look=(0, -10), t0=t0, tears=False)
        img = tint(img, (0, 6, 20), 0.3 * sstep(t0, t0 + 0.4, t))
        ents = []
        if t >= WORDS["S09"][2][1]:
            ents.append((reveal("S09", t, [("24", 2, 3), ("saat", 4, 4), ("hayatta", 5, 5), ("kal.", 6, 6)]), (255, 240, 200, 255), 54))
        if t >= WORDS["S10"][0][1]:
            left = 24 * 3600 - 1 - int(max(0, t - WORDS["S10"][2][1]))
            lab = reveal("S10", t, [("Kalan", 0, 0), ("süre:", 1, 1)])
            if t >= WORDS["S10"][2][1]: lab += f"  {left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}"
            ents.append((lab, (255, 214, 90, 255), 50))
        draw_panel(img, t, 590, GOLDC, "◆  YENİ GÖREV  ◆", ents, t0 + 0.1, M("umay") - 0.35, h=360)
        return np.asarray(img.convert("RGB"))
    if kind == "turn":
        img = shot_kayra(t, "flat_path_blur", 1.5, 880, expr="shocked", look=(int(-22 * sstep(t0, t0 + 0.35, t)), 0), t0=t0)
        return np.asarray(img.convert("RGB"))
    if kind == "umay_ws":
        img = bgview(BG["flat_path"], 1.0 + 0.04 * (t - t0) / 2)
        u = P2.umay("whisper", None, round(lips.blink(t, 5) * 2) / 2, 0.3)
        img.alpha_composite(u, (int(745 - u.width / 2), int(1330 - 1290 * 0.3 + breathe(t, 2))))
        back = P2.kayra_back_view("tunic", 0.95)
        img.alpha_composite(back, (int(290 - back.width / 2), 1060))
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "umay_cu":
        sp = kw.get("speak"); ex = kw.get("expr", "whisper")
        m = None
        if talking(sp, t):
            mm = lips.mouth(sp, t, closed="none"); m = None if mm == "none" else mm
        tears = 0.0 if ex != "cry" else round(min(1.0, (t - t0) / 1.6) * 4) / 4
        sc = 1.45
        zz = 1 + 0.05 * min(1, (t - t0) / 3)
        img = bgview(BG["flat_path_blur"], 1.05, 900, None)
        u = P2.umay(ex, m, round(lips.blink(t, 5) * 2) / 2, sc, tears)
        if zz != 1: u = u.resize((int(u.width * zz), int(u.height * zz)), Image.BILINEAR)
        shake = 3 if ex == "cry" else 0
        img.alpha_composite(u, (int(540 - 350 * sc * zz + random.uniform(-shake, shake)), int(860 - FACE_UP - 260 * sc * zz + breathe(t, 3) + random.uniform(-shake, shake))))
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "k_final":
        span = max(0.5, M("idblack") - t0)
        z = 1.0 + 0.4 * sstep(t0, M("idblack"), t)
        img = shot_kayra(t, "flat_path_blur", 1.5, 880, z=z, expr="scared", look=(0, 0), t0=t0, push=0.0)
        arr = np.asarray(img.convert("RGB")).astype(np.float32)
        k = sstep(t0, M("idblack"), t)
        yy, xx = np.ogrid[0:H, 0:W]
        v = 1 - 0.75 * k * np.clip(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - 900) / (H * 0.45)) ** 2, 0, 1)
        g = arr.mean(axis=2, keepdims=True); arr = arr * (1 - 0.5 * k) + g * 0.5 * k
        img = Image.fromarray((arr * v[..., None]).clip(0, 255).astype(np.uint8)).convert("RGBA")
        caption(img, t)
        return np.asarray(img.convert("RGB"))
    if kind == "idblack":
        img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
        if "S11" in WORDS and t >= lstart("S11") - 0.05:
            txt = reveal("S11", t, [("KİMLİK", 0, 0), ("EŞLEŞMESİ...", 1, 1)])
            d.text((W / 2, 880), txt, font=fnt(FM, 54), fill=(120, 210, 255), anchor="mm")
            if t >= w0("S11", 2):
                k = sstep(w0("S11", 2), w0("S11", 2) + 0.3, t)
                d.text((W / 2, 980), "TAMAMLANDI.", font=fnt(FM, 70), fill=(int(255 * k), int(90 * k), int(90 * k)), anchor="mm")
        arr = np.asarray(img).astype(np.float32)
        arr = np.clip(arr + np.asarray(img.filter(ImageFilter.GaussianBlur(14))).astype(np.float32), 0, 255).astype(np.uint8)
        if "S11" in WORDS and w0("S11", 2) <= t < w0("S11", 2) + 0.25: arr = glitch(arr, 0.9, rnd)
        return arr
    if kind == "end":
        img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
        a = sstep(t0 + 0.2, t0 + 0.8, t); c = lambda col, k=a: tuple(int(v * k) for v in col)
        d.text((W / 2, 800), "BÖLÜM 1", font=fnt(FB, 96), fill=c((240, 240, 240)), anchor="mm")
        d.text((W / 2, 910), "Mezardaki Kayra kimdi?", font=fnt(FI, 52), fill=c((255, 214, 90)), anchor="mm")
        b = sstep(t0 + 1.0, t0 + 1.6, t)
        d.text((W / 2, 1070), "Bölüm 2 yarın 21:00'de", font=fnt(FB, 40), fill=c((180, 210, 255), b), anchor="mm")
        d.text((W / 2, 1140), "Takip et, kaçırma.", font=fnt(FB, 40), fill=c((180, 210, 255), b), anchor="mm")
        return np.asarray(img)
    return np.zeros((H, W, 3), np.uint8)

def render_scene(name):
    a, b = [(x, y) for n, x, y in SCENES if n == name][0]
    n0, n1 = round(MARKS[a] * FPS), round(MARKS[b] * FPS)
    os.makedirs("render5", exist_ok=True)
    out, tmp = f"render5/{name}.mp4", f"render5/{name}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(np.ascontiguousarray(frame_at(n / FPS)).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)
    print("rendered", name, n1 - n0, "frames", flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "still":
        for s in sys.argv[2:]:
            t = float(s); Image.fromarray(frame_at(t)).save(f"s5_{t:06.2f}.png")
    elif sys.argv[1] == "scene":
        for n in sys.argv[2:]: render_scene(n)
    elif sys.argv[1] == "shots":
        for t, k, kw in SHOTS: print(f"{t:7.2f}  {k}  {kw}")
