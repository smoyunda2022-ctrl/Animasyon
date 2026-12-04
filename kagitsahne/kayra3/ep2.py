"""Episode 2 "Kara Orman" - cut-out renderer.
Usage: python3 ep2.py still <t> ... | scene <name> ... | shots"""
import os, sys, math, random, subprocess, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from timeline import CUES, MARKS, LINES, SCENES, TOTAL
import words
from words import WORDS, reveal, toks, phrase_chunks
import puppet2 as P2
from puppet2 import HYU
import lips
from ui import draw_panel, glitch, sstep, with_alpha, fnt, wrap, BLUE, RED, GOLDC, FB, FM
from wolf import wolf
from props import potion, hand_potions, sword_ground

# the warning heard twice uses one recording: give the second cue its own word timings
if "S01b" not in WORDS:
    s = CUES["S01b"][0]; WORDS["S01b"] = [(w, s + a, s + b) for w, a, b in words._W["S01"]]

W, H, FPS = 1080, 1920, 30
FI = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"
SAFE_CX = 512
FACE_UP = 120
WM_BAND = (270, 352)
HUD_Y = 372            # player HUD sits right under the watermark band
PANEL_Y = 650          # system toasts (Kayra is framed small under them)
GREEN = (110, 255, 150)
M = lambda n: MARKS[n]
def w0(i, k): return WORDS[i][k][1]
def lend(i): return WORDS[i][-1][2]
def lstart(i): return WORDS[i][0][1]

def L(name): return Image.open(f"assets/{name}.png").convert("RGBA")
BG = {n: L(n) for n in ["flat_path", "flat_path_blur", "flat_path_notomb", "forest", "forest_blur", "forest_tree", "forest_tree_blur", "forest_bushes"]}

def bgview(img, z=1.0, cx=None, cy=None, angle=0.0):
    iw, ih = img.size
    cw, ch = W / z, H / z
    cx = iw / 2 if cx is None else cx; cy = ih / 2 if cy is None else cy
    cw, ch = min(cw, iw), min(ch, ih)
    cx = min(max(cx, cw / 2), iw - cw / 2); cy = min(max(cy, ch / 2), ih - ch / 2)
    out = img.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
    return out

def place(img, fig, x, y_head, scale, hy=HYU):
    img.alpha_composite(fig, (int(x - fig.width / 2), int(y_head - FACE_UP - hy * scale)))

def tint(img, col, a):
    if a <= 0: return img
    return Image.blend(img, Image.new("RGBA", img.size, col + (255,)), min(1, a))

def rgb(img): return np.asarray(img.convert("RGB"))
def breathe(t, amp=4): return math.sin(t * 1.8) * amp
def talking(i, t): return i in CUES and CUES[i][0] <= t <= CUES[i][0] + CUES[i][1]

# ---------------- captions ----------------
_ALL = None
def _chunks():
    global _ALL
    if _ALL is None:
        lst = []
        for i in WORDS:
            if i in LINES and LINES[i][0] in "KG":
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

# ---------------- game state ----------------
def hp_at(t):
    hp = 50.0
    for t_hit, a, b in [(M("bite1") + 0.45, 50, 12), (M("bite2") + 0.35, 12, 3), (M("gulp") + 0.2, 3, 50)]:
        if t >= t_hit:
            k = sstep(t_hit, t_hit + (1.0 if b > a else 0.35), t); hp = a + (b - a) * k
    if t < M("recap"): hp = 3
    return hp

def level_at(t): return 2 if t >= w0("S07", 2) else 1

QUEST_T0 = 23 * 3600 + 12 * 60 + 40
def timer_at(t):
    tt = t if t >= M("recap") else M("bite2") + 0.6
    return max(0, QUEST_T0 - int(max(0, tt - M("forest"))))

def hud(img, t, alpha=1.0):
    if alpha <= 0.01: return
    hp = hp_at(t); lv = level_at(t)
    lay = Image.new("RGBA", (W, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([65, 4, 520, 82], 14, fill=(8, 14, 26, 190), outline=(90, 200, 255, 160), width=2)
    lvl_glow = sstep(w0("S07", 2), w0("S07", 2) + 0.2, t) * (1 - sstep(w0("S07", 2) + 1.2, w0("S07", 2) + 2.0, t))
    d.text((84, 24), "KAYRA", font=fnt(FB, 26), fill=(230, 236, 245), anchor="lm")
    d.text((190, 24), f"Sv. {lv}", font=fnt(FB, 26), fill=(255, 214, 90) if lvl_glow > 0.1 else (180, 200, 220), anchor="lm")
    frac = max(0.0, min(1.0, hp / 50))
    crit = hp <= 5
    blink = crit and int(t * 6) % 2 == 0
    col = (230, 50, 60) if hp < 20 else ((120, 220, 120) if hp > 35 else (240, 190, 70))
    d.rounded_rectangle([84, 46, 420, 66], 8, fill=(40, 20, 24))
    if frac > 0: d.rounded_rectangle([84, 46, 84 + max(16, 336 * frac), 66], 8, fill=(255, 120, 120) if blink else col)
    d.text((434, 56), f"{int(round(hp))}/50", font=fnt(FB, 24), fill=(255, 140, 140) if crit else (230, 236, 245), anchor="lm")
    left = timer_at(t)
    d.rounded_rectangle([700, 4, 960, 82], 14, fill=(8, 14, 26, 190), outline=(255, 200, 90, 160), width=2)
    d.text((830, 26), "KALAN SÜRE", font=fnt(FB, 20), fill=(255, 214, 90), anchor="mm")
    d.text((830, 58), f"{left // 3600:02d}:{left % 3600 // 60:02d}:{left % 60:02d}", font=fnt(FM, 32), fill=(240, 236, 220), anchor="mm")
    if alpha < 0.999: lay = with_alpha(lay, alpha)
    img.alpha_composite(lay, (0, HUD_Y))

def pop_number(img, t, t0, text, col, x, y, size=96, dur=1.0):
    if not (t0 <= t < t0 + dur): return
    p = (t - t0) / dur
    s = 1.0 + 0.6 * math.exp(-p * 10)
    a = 1 - sstep(0.6, 1.0, p)
    lay = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.text((x, 150), text, font=fnt(FB, int(size * s)), fill=col + (255,), anchor="mm", stroke_width=6, stroke_fill=(20, 10, 10, 255))
    img.alpha_composite(with_alpha(lay, a), (0, int(y - 150 - 90 * p)))

def flash(arr, t, t0, dur=0.15, col=(255, 255, 255), k=0.85):
    if not (t0 <= t < t0 + dur): return arr
    a = k * (1 - (t - t0) / dur)
    return (arr.astype(np.float32) * (1 - a) + np.array(col, np.float32) * a).clip(0, 255).astype(np.uint8)

def vignette(arr, col, k, cy=900):
    if k <= 0: return arr
    yy, xx = np.ogrid[0:H, 0:W]
    v = np.clip(((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - cy) / (H * 0.5)) ** 2, 0, 1)[..., None] * k
    return (arr.astype(np.float32) * (1 - v) + np.array(col, np.float32) * v).clip(0, 255).astype(np.uint8)

def rotate_frame(img, ang):
    if abs(ang) < 0.05: return img
    big = img.resize((int(W * 1.12), int(H * 1.12)), Image.BILINEAR).rotate(ang, resample=Image.BILINEAR)
    return big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))

def moon(img, t, x, y, r=78):
    red = sstep(M("moon") + 0.6, M("moon") + 2.4, t)
    c0, c1 = np.array([240, 232, 200]), np.array([226, 46, 46])
    c = tuple(int(v) for v in c0 * (1 - red) + c1 * red)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse([x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2], fill=c + (int(60 + 60 * red),))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)
    d.ellipse([x - r, y - r, x + r, y + r], fill=c, outline=(52, 38, 34), width=4)
    for dx, dy, rr in [(-24, -18, 14), (20, 22, 10), (26, -30, 8)]:
        d.ellipse([x + dx - rr, y + dy - rr, x + dx + rr, y + dy + rr], fill=tuple(int(v * 0.88) for v in c))

def particles(img, t, t0, x, y, col, n=26, dur=1.2, spread=220, rise=420, seed=1, plus=False):
    if not (t0 <= t < t0 + dur): return
    p = (t - t0) / dur; rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for k in range(n):
        dx = rnd.uniform(-spread, spread); dl = rnd.uniform(0, 0.3); sp = rnd.uniform(0.6, 1.2)
        q = max(0, min(1, (p - dl) / (1 - dl)))
        if q <= 0 or q >= 1: continue
        px = x + dx * (0.4 + 0.6 * q); py = y - rise * sp * q
        a = int(255 * (1 - q)); s = rnd.uniform(8, 16)
        if plus:
            d.rectangle([px - s, py - s / 3, px + s, py + s / 3], fill=col + (a,)); d.rectangle([px - s / 3, py - s, px + s / 3, py + s], fill=col + (a,))
        else:
            d.ellipse([px - s / 2, py - s / 2, px + s / 2, py + s / 2], fill=col + (a,))

# ---------------- characters ----------------
def kayra_fig(t, pose="rest", expr="neutral", scale=1.0, speak=None, look=(0, 0), sword=False, tears=False, eyes_closed=0.0, run=0):
    m = lips.mouth(speak, t, closed=None) if (speak and talking(speak, t)) else None
    b = max(lips.blink(t, 1), eyes_closed)
    return P2.kayra("tunic", pose, expr, m, b, look, scale, sword, tears, run)

def shot_kayra(t, bg="forest_tree_blur", scale=1.5, y_head=880, x=540, z=1.0, pose="rest", expr="neutral", speak=None, look=(0, 0),
               sword=False, tears=False, eyes_closed=0.0, push=0.03, t0=0.0, shake=0.0, bgcy=None, bgcx=None):
    zz = z * (1 + push * min(1, max(0, t - t0) / 3))
    img = bgview(BG[bg], 1.0 + (zz - 1) * 0.5, bgcx, bgcy)
    fig = kayra_fig(t, pose, expr, scale, speak, look, sword, tears, eyes_closed)
    if abs(zz - 1) > 0.002: fig = fig.resize((int(fig.width * zz), int(fig.height * zz)), Image.BILINEAR)
    bob = breathe(t) + (-lips.level(speak, t) * 6 if speak else 0)
    sx = random.uniform(-shake, shake); sy = random.uniform(-shake, shake)
    place(img, fig, x + sx, y_head + bob + sy, scale * zz)
    return img

def kayra_full(img, t, x, ground, scale=0.55, pose="rest", expr="neutral", sword=False, look=(0, 0), run=0, bob=0.0):
    fig = kayra_fig(t, pose, expr, scale, None, look, sword, run=run)
    img.alpha_composite(fig, (int(x - fig.width / 2), int(ground - 1300 * scale - bob)))

def wolf_at(img, x, ground, pose="growl", mouth="snarl", eye="yellow", scale=0.6, dy=0.0, alpha=1.0, t=None, rot=0.0):
    wag = 0
    if t is not None:
        dy += math.sin(t * 4.2) * 5 * scale
        wag = int(round(math.sin(t * 9) * 1.2)) if pose not in ("lunge", "hurt") else 0
    wf = wolf(pose, mouth, eye, scale, wag)
    if abs(rot) > 0.1: wf = wf.rotate(rot, resample=Image.BILINEAR, expand=True)
    if alpha < 0.999: wf = with_alpha(wf, alpha)
    img.alpha_composite(wf, (int(x - wf.width / 2), int(ground - 640 * scale + dy)))

def smear(img, t, t_hit, cx, cy, r, a0=-110, a1=10, dur=0.14):
    if not (t_hit - 0.06 <= t < t_hit + dur): return
    k = 1 - max(0, t - t_hit) / dur
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for w, a in [(34, 70), (18, 160), (8, 255)]:
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=(255, 255, 255, int(a * k)), width=w)
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))

def hitstop(x, at, dur=0.08):
    return at if at <= x < at + dur else x

def umay_fig(t, expr, speak, scale, tears=0.0):
    m = None
    if speak and talking(speak, t):
        mm = lips.mouth(speak, t, closed="none"); m = None if mm == "none" else mm
    return P2.umay(expr, m, round(lips.blink(t, 5) * 2) / 2, scale, tears)

def panel(img, t, i, header, color, t_open, t_close, text=None, size=46, y=PANEL_Y, h=230, extra=None):
    ents = []
    if i and t >= lstart(i) - 0.05:
        ents.append((reveal(i, t, toks(i, text)), (240, 244, 255, 255), size))
    if extra: ents += extra
    draw_panel(img, t, y, color, header, ents, t_open, t_close, h=h)

# ---------------- shot list ----------------
def build_shots():
    S = []
    def add(t, fn, **kw): S.append((t, fn, kw))
    add(M("hook"), "hook")
    add(M("recap"), "recap")
    add(M("grave"), "umay_ws")
    add(lstart("G01") - 0.15, "umay_cu", expr="whisper", speak="G01")
    add(CUES["G02"][0] - 0.05, "umay_cu", expr="whisper", speak="G02")
    add(w0("G02", 2) - 0.1, "hand")
    add(M("zone"), "zone")
    add(lstart("K01") - 0.12, "k_cu", bg="flat_path_blur", expr="shocked", speak="K01", look=(-14, 0))
    add(w0("K01", 2) - 0.1, "empty_ws")
    add(M("forest"), "forest_ws")
    add(lstart("K03") - 0.12, "k_cu", bg="forest_tree_blur", expr="scared", speak="K03", look_scan=True)
    add(w0("K03", 3) - 0.1, "tree_back")
    add(lend("K03") + 0.2, "bush_eyes")
    add(M("wolf_in"), "wolf_in")
    add(lstart("K04") - 0.12, "k_cu", bg="forest_blur", expr="smug", speak="K04", pose="sword_low", sword="stick")
    add(w0("K04", 4) - 0.1, "k_cu", bg="forest_blur", expr="smug", speak="K04", pose="fist_up", sword="stick", push=0.08)
    add(M("hit1"), "hit1")
    add(lstart("K05") - 0.12, "k_cu", bg="forest_blur", expr="shocked", speak="K05", pose="sword_low", sword="stick")
    add(M("bite1"), "bite", hp_from=50)
    add(lstart("K06") - 0.12, "hurt_cu", speak="K06")
    add(M("bite2"), "bite", hp_from=12, quick=True)
    add(M("bite2") + 0.75, "critical")
    add(M("drink"), "hurt_cu", speak="K07", desperate=True)
    add(w0("K07", 1) - 0.1, "potion_cu")
    add(M("gulp"), "heal")
    add(M("read"), "k_cu", bg="forest_blur", expr="angry", speak="K08", pose="sword_low", sword="stick", push=0.06)
    add(w0("K08", 2) - 0.1, "wolf_crouch")
    add(w0("K08", 4) - 0.1, "k_cu", bg="forest_blur", expr="angry", speak="K08", pose="fist_up", sword="stick", push=0.25)
    add(M("strike"), "strike")
    add(M("win"), "win")
    add(M("loot"), "loot")
    add(M("smirk"), "k_cu", bg="forest_blur", expr="smug", speak="K09", pose="fist_up", sword=True, push=0.05)
    add(M("moon"), "moon")
    add(M("howl"), "howl")
    add(M("pack"), "pack")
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

def hud_on(t):
    """HUD visible from the forest on (and in the cold open)"""
    if t < M("recap"): return 1.0
    return sstep(M("forest") + 1.0, M("forest") + 1.6, t) * (1 - sstep(M("end") - 0.6, M("end") - 0.2, t))

# ---------------- recap (sped-up clips of episode 1) ----------------
EP1 = "../kayra/render5/video.mp4"   # episode 1 without watermark (the final overlay adds it once)
RECAP_CLIPS = [(48.60, 51.70), (149.85, 153.80)]   # ölüm kalıcıdır / seni biz gömmüştük
RECAP_SPEED = 1.0
RECAP_INTRO = 2.0
def recap_src(t):
    x = (t - M("recap") - RECAP_INTRO) * RECAP_SPEED
    if x < 0: return RECAP_CLIPS[0][0], 0
    acc = 0.0
    for k, (a, b) in enumerate(RECAP_CLIPS):
        if x < acc + (b - a): return a + (x - acc), k
        acc += b - a
    return RECAP_CLIPS[-1][1] - 0.04, len(RECAP_CLIPS) - 1

_ep1_cache = {}
def ep1_frame(src):
    n = int(round(src * FPS))
    if n in _ep1_cache: return _ep1_cache[n]
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{n / FPS:.4f}", "-i", EP1, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    arr = np.frombuffer(raw, np.uint8).reshape(H, W, 3) if len(raw) == W * H * 3 else np.zeros((H, W, 3), np.uint8)
    if len(_ep1_cache) > 8: _ep1_cache.clear()
    _ep1_cache[n] = arr
    return arr

class Ep1Stream:
    """sequential decode for scene renders (one ffmpeg process for the whole recap)"""
    def __init__(self):
        n = len(RECAP_CLIPS)
        fc = ["[0:v]split=" + str(n) + "".join(f"[s{k}]" for k in range(n))]
        for k, (a, b) in enumerate(RECAP_CLIPS):
            fc.append(f"[s{k}]trim={a}:{b},setpts=(PTS-STARTPTS)/{RECAP_SPEED}[v{k}]")
        fc.append("".join(f"[v{k}]" for k in range(len(RECAP_CLIPS))) + f"concat=n={len(RECAP_CLIPS)}:v=1:a=0,fps={FPS}[o]")
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", EP1, "-filter_complex", ";".join(fc), "-map", "[o]", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = np.zeros((H, W, 3), np.uint8); self.n = 0
    def frame(self, k):
        while self.n <= k:
            raw = self.p.stdout.read(W * H * 3)
            if len(raw) < W * H * 3: break
            self.last = np.frombuffer(raw, np.uint8).reshape(H, W, 3); self.n += 1
        return self.last
STREAM = None

# ---------------- frame ----------------
def frame_at(t):
    random.seed(int(t * 1000) + 11)
    rnd = random.Random(int(t * 1000))
    t0, kind, kw = shot_at(t)
    out = _frame(t, t0, kind, kw, rnd)
    return out

def _frame(t, t0, kind, kw, rnd):
    if kind == "hook":
        x = t - t0
        img = shot_kayra(t, "forest_tree_blur", 1.5, 860, expr="scared", tears=True, look=(18, -6), shake=6, bgcy=1300)
        lg = sstep(M("hook_hit") - 0.55, M("hook_hit"), t)
        if lg > 0:  # the wolf leaps at the camera from the right
            sc = 0.9 + 1.4 * lg
            wolf_at(img, 1150 - 700 * lg, 1500 + 300 * lg, "lunge", "open", "yellow", round(sc, 2))
        img = rotate_frame(img, 7)
        img = Image.fromarray(vignette(rgb(img), (120, 0, 10), 0.55 + 0.15 * math.sin(t * 9))).convert("RGBA")
        hud(img, t)
        if t >= lstart("S01") - 0.05:
            panel(img, t, "S01", "⚠  UYARI  ⚠", RED, lstart("S01") - 0.1, None, size=54, y=1080)
        arr = rgb(img)
        arr = flash(arr, t, 0.0, 0.25, (255, 60, 60), 0.6)
        if M("hook_hit") <= t: return np.zeros((H, W, 3), np.uint8) if t > M("hook_hit") + 0.08 else np.full((H, W, 3), 255, np.uint8)
        return arr
    if kind == "recap":
        x = t - t0
        if STREAM is not None: arr = STREAM.frame(max(0, int(round((t - M("recap") - RECAP_INTRO) * FPS))))
        else: arr = ep1_frame(recap_src(t)[0])
        src = Image.fromarray(arr)
        back = src.resize((108, 192), Image.BILINEAR).resize((W, H), Image.BILINEAR)
        img = Image.fromarray((np.asarray(back).astype(np.float32) * 0.35).astype(np.uint8)).convert("RGBA")
        inset = src.crop((0, 352, 1080, 1248)).resize((895, 743), Image.BILINEAR)
        ia = np.asarray(inset).astype(np.float32); g = ia.mean(axis=2, keepdims=True); ia = ia * 0.8 + g * 0.2; ia[::5] *= 0.85
        img.alpha_composite(Image.fromarray(np.clip(ia, 0, 255).astype(np.uint8)).convert("RGBA"), (65, 462))
        d = ImageDraw.Draw(img)
        d.rectangle([63, 460, 961, 1206], outline=(255, 214, 90), width=3)
        a = sstep(t0, t0 + 0.3, t)
        d.rounded_rectangle([65, 372, 560, 446], 12, fill=(0, 0, 0, int(200 * a)))
        d.text((90, 409), "ÖNCEKİ BÖLÜMDE", font=fnt(FB, 40), fill=(255, 214, 90, int(255 * a)), anchor="lm")
        d.rounded_rectangle([830, 372, 960, 446], 12, fill=(0, 0, 0, int(200 * a)))
        d.text((895, 409), "▶▶", font=fnt(FB, 40), fill=(240, 240, 240, int(255 * a)), anchor="mm")
        xx = t - M("recap") - RECAP_INTRO
        if xx < 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
            dl.rectangle([63, 460, 961, 1206], fill=(0, 0, 0, 170))
            dl.text((SAFE_CX, 790), "ÖNCEKİ BÖLÜMDE", font=fnt(FB, 84), fill=(255, 214, 90, 255), anchor="mm")
            dl.text((SAFE_CX, 890), "KAYRA  •  Bölüm 1", font=fnt(FB, 40), fill=(230, 230, 240, 255), anchor="mm")
            img.alpha_composite(lay)
        out = rgb(img)
        acc = 0.0; dip = 1.0
        for (a0, b0) in RECAP_CLIPS:
            ln = b0 - a0
            if acc <= xx < acc + ln: dip = sstep(acc, acc + 0.15, xx) * (1 - sstep(acc + ln - 0.15, acc + ln, xx))
            acc += ln
        if xx >= 0: out = (out.astype(np.float32) * (0.15 + 0.85 * dip)).astype(np.uint8)
        if t < t0 + 0.3: out = (out.astype(np.float32) * sstep(t0, t0 + 0.3, t)).astype(np.uint8)
        return (out.astype(np.float32) * (1 - sstep(M("grave") - 0.25, M("grave"), t))).astype(np.uint8)
    if kind == "umay_ws":
        img = bgview(BG["flat_path"], 1.0 + 0.04 * (t - t0) / 2)
        u = umay_fig(t, "whisper", None, 0.3, 0.5)
        img.alpha_composite(u, (int(745 - u.width / 2), int(1330 - 1290 * 0.3 + breathe(t, 2))))
        back = P2.kayra_back_view("tunic", 0.95)
        img.alpha_composite(back, (int(290 - back.width / 2), 1060))
        return (rgb(img).astype(np.float32) * sstep(t0, t0 + 0.35, t)).astype(np.uint8)
    if kind == "umay_cu":
        sp = kw.get("speak"); sc = 1.45
        zz = 1 + 0.05 * min(1, (t - t0) / 3)
        img = bgview(BG["flat_path_blur"], 1.05, 900, None)
        u = umay_fig(t, kw.get("expr", "whisper"), sp, sc, 0.5)
        if zz != 1: u = u.resize((int(u.width * zz), int(u.height * zz)), Image.BILINEAR)
        img.alpha_composite(u, (int(540 - 350 * sc * zz), int(860 - FACE_UP - 260 * sc * zz + breathe(t, 3))))
        caption(img, t)
        return rgb(img)
    if kind == "hand":
        x = t - t0
        img = bgview(BG["flat_path_blur"], 1.1, 650, 1500)
        hp_ = hand_potions(2)
        rise = 1 - sstep(0, 0.5, x)
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gy = 470 + 1100 * 0.66 + rise * 500
        gd.ellipse([300, gy - 260, 780, gy + 120], fill=(255, 60, 70, int(70 + 40 * math.sin(t * 5))))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
        img.alpha_composite(hp_, (0, int(470 + rise * 500)))
        if t >= lstart("S03") - 0.3:
            panel(img, t, "S03", "◆  ENVANTER  ◆", GOLDC, lstart("S03") - 0.2, M("zone") - 0.05, text="Kırmızı İksir, 2 adet... envantere eklendi.", size=44, y=560)
        if t < lstart("S03") - 0.25: caption(img, t, 560)
        return rgb(img)
    if kind == "zone":
        img = shot_kayra(t, "flat_path_blur", 1.0, 1180, expr="neutral", look=(0, -10), t0=t0)
        ents = []
        if t >= lstart("S04") - 0.05: ents.append((reveal("S04", t, [(w, k, k) for k, w in enumerate("Görev bölgesi: Kara Orman.".split())]), (240, 244, 255, 255), 44))
        if t >= w0("S04", 4) - 0.05: ents.append((reveal("S04", t, [(w, k + 4, k + 4) for k, w in enumerate("Bölgeden ayrılırsan görev başarısız sayılır.".split())]), (255, 170, 150, 255), 40))
        draw_panel(img, t, PANEL_Y, GOLDC, "◆  GÖREV BÖLGESİ  ◆", ents, t0 + 0.05, lend("S04") + 0.35, h=330)
        return rgb(img)
    if kind == "k_cu":
        look = kw.get("look", (0, 0))
        if kw.get("look_scan"): look = (int(18 * math.sin((t - t0) * 2.4)), -4)
        img = shot_kayra(t, kw.get("bg", "forest_blur"), 1.5, 880, expr=kw.get("expr", "neutral"), pose=kw.get("pose", "rest"),
                         speak=kw.get("speak"), sword=kw.get("sword", False), t0=t0, push=kw.get("push", 0.03), look=look,
                         tears=kw.get("tears", False))
        if kind == "k_cu" and kw.get("pose") == "fist_up" and kw.get("push", 0) >= 0.2:   # "Şimdi!" punch-in
            pass
        if hud_on(t) > 0: hud(img, t, hud_on(t))
        caption(img, t)
        arr = rgb(img)
        if kw.get("sword") is True: arr = flash(arr, t, t0, 0.2, (255, 240, 200), 0.5)
        return arr
    if kind == "empty_ws":
        x = t - t0
        img = bgview(BG["flat_path"], 1.0 + 0.03 * x / 3)
        # where she stood: a drift of petals and fog
        d = ImageDraw.Draw(img)
        rr = random.Random(5)
        for k in range(14):
            px = 745 + rr.uniform(-120, 120) + math.sin(t * 1.5 + k) * 20; py = 1120 + ((x * 60 + k * 47) % 260)
            d.ellipse([px - 7, py - 4, px + 7, py + 4], fill=rr.choice([(240, 200, 210), (250, 240, 200), (220, 180, 230)]))
        back = P2.kayra_back_view("tunic", 0.95)
        img.alpha_composite(back, (int(290 - back.width / 2), 1060 + int(breathe(t, 3))))
        caption(img, t)
        a = 1 - sstep(M("forest") - 0.5, M("forest"), t)
        return (rgb(img).astype(np.float32) * a).astype(np.uint8)
    if kind == "forest_ws":
        x = t - t0
        img = bgview(BG["forest"], 1.0 + 0.05 * min(1, x / 6))
        moon(img, t, 880, 600, 58)
        walk = 1 - sstep(4.0, 5.0, x)
        ks = 0.85 - 0.35 * min(1, x / 5)
        back = P2.kayra_back_view("tunic", round(ks, 2))
        bob = abs(math.sin(t * 7)) * 12 * walk
        img.alpha_composite(back, (int(560 - back.width / 2), int(2040 - 380 * min(1, x / 5) - 1300 * ks - bob)))
        # zone banner
        ba = sstep(0.3, 0.8, x) * (1 - sstep(3.2, 3.8, x))
        if ba > 0:
            lay = Image.new("RGBA", (W, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.line([(212, 60), (812, 60)], fill=(255, 214, 90, 200), width=2); d.line([(212, 170), (812, 170)], fill=(255, 214, 90, 200), width=2)
            d.text((SAFE_CX, 112), "KARA ORMAN", font=fnt(FB, 78), fill=(240, 236, 220, 255), anchor="mm", stroke_width=4, stroke_fill=(10, 10, 20, 255))
            d.text((SAFE_CX, 196), "Tehlike: Sv. 5+", font=fnt(FB, 32), fill=(255, 120, 110, 255), anchor="mm", stroke_width=3, stroke_fill=(10, 10, 20, 255))
            img.alpha_composite(with_alpha(lay, ba), (0, 560))
        hud(img, t, hud_on(t))
        caption(img, t)
        return (rgb(img).astype(np.float32) * sstep(t0, t0 + 0.5, t)).astype(np.uint8)
    if kind == "tree_back":
        x = t - t0
        img = bgview(BG["forest_tree"], 1.05, 760, 1250)
        kx = 560 + 140 * sstep(0, 0.6, x)
        fig = kayra_fig(t, "rest", "scared", 1.15, "K03", (-12, -4))
        place(img, fig, kx, 900 + breathe(t, 3), 1.15)
        hud(img, t, hud_on(t)); caption(img, t)
        return rgb(img)
    if kind == "bush_eyes":
        x = t - t0
        img = bgview(BG["forest_bushes"], 1.0 + 0.06 * x / 2)
        d = ImageDraw.Draw(img)
        a = sstep(0.25, 0.6, x)
        bl = 1 - min(1, abs(x - 1.0) / 0.06) if abs(x - 1.0) < 0.06 else 0
        for ex, ey in [(470, 980), (590, 980)]:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
            gd.ellipse([ex - 60, ey - 40, ex + 60, ey + 40], fill=(255, 210, 60, int(120 * a)))
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(24)))
            hh = 16 * (1 - bl)
            d.polygon([(ex - 34, ey), (ex, ey - hh), (ex + 34, ey), (ex, ey + hh)], fill=(255, 220, 80, int(255 * a)))
            d.ellipse([ex - 6, ey - hh * 0.8, ex + 6, ey + hh * 0.8], fill=(20, 10, 10, int(255 * a)))
        hud(img, t, hud_on(t))
        return rgb(img)
    if kind == "wolf_in":
        x = t - t0
        img = bgview(BG["forest"], 1.08, 650, 1400)
        moon(img, t, 830, 600)
        p = sstep(0, 1.3, x)
        kayra_full(img, t, 300, 1300, 0.55, "sword_low", "scared", "stick", look=(10, 0))
        wx = 1250 - 430 * p
        if p < 1:
            wolf_at(img, wx, 1300, "walk_a" if int(x / 0.16) % 2 == 0 else "walk_b", "closed", "yellow", 0.62, dy=-abs(math.sin(x * math.pi / 0.16)) * 6, t=t)
        else:
            wolf_at(img, wx, 1300, "growl", "open" if int(t * 6) % 3 == 0 else "snarl", "yellow", 0.62, t=t)
        hud(img, t, hud_on(t)); caption(img, t)
        return rgb(img)
    if kind == "hit1":
        x = t - t0
        img = bgview(BG["forest"], 1.08, 650, 1400)
        moon(img, t, 830, 600)
        xs = hitstop(x, 0.45)
        run = sstep(0, 0.3, xs)
        kx = 300 + 150 * run
        if xs < 0.3: kayra_full(img, t, kx, 1300, 0.55, "run_a" if int(xs / 0.1) % 2 == 0 else "run_b", "angry", "stick", run=1 if int(xs / 0.1) % 2 == 0 else -1, bob=abs(math.sin(xs * 31)) * 14)
        else: kayra_full(img, t, kx, 1300, 0.55, "fist_up" if xs < 0.43 else "reach", "angry", "stick")
        smear(img, t, t0 + 0.43, int(kx + 40), 1300 - 560, 230)
        flinch = 0.45 <= xs < 0.7
        stag = 14 * math.exp(-max(0, xs - 0.45) * 8) if xs > 0.45 else 0
        wolf_at(img, 860 + stag, 1300, "hurt" if flinch else "growl", "open" if flinch else "snarl", "squint" if flinch else "yellow", 0.62, t=t)
        pop_number(img, t, t0 + 0.45, "3", (255, 255, 255), 820, 820, 110)
        hud(img, t, hud_on(t))
        arr = flash(rgb(img), t, t0 + 0.45, 0.1, (255, 255, 255), 0.5)
        if 0.45 <= x < 0.7: arr = np.roll(arr, int(10 * math.sin(x * 80) * (1 - (x - 0.45) / 0.25)), axis=1)
        return arr
    if kind == "bite":
        x = t - t0
        quick = kw.get("quick", False)
        crouch = 0.25 if quick else 0.45
        img = bgview(BG["forest_blur"], 1.1, 650, 1300)
        moon(img, t, 830, 600)
        hit = crouch + 0.1
        if x < crouch:
            wolf_at(img, 700 + 6 * math.sin(x * 70), 1330, "crouch", "open" if int(x * 8) % 2 else "snarl", "yellow", 0.9, t=t)
        else:
            k = sstep(crouch, hit, x)
            for gk, ga in [(max(0, k - 0.35), 0.25), (max(0, k - 0.18), 0.45)]:
                wolf_at(img, 700 - 260 * gk, 1330 + 260 * gk, "lunge", "open", "yellow", round(0.9 + 1.0 * gk, 2), alpha=ga)
            wolf_at(img, 700 - 260 * k, 1330 + 260 * k, "lunge", "open", "yellow", round(0.9 + 1.0 * k, 2))
        dmg = int(round(kw["hp_from"] - (12 if not quick else 3)))
        img = rotate_frame(img, -6 * sstep(t0 + hit, t0 + hit + 0.1, t))
        hud(img, t, hud_on(t))
        pop_number(img, t, t0 + hit + 0.05, f"-{dmg}", (255, 70, 70), 540, 880, 120, 0.8)
        arr = rgb(img)
        if x > hit:
            arr = vignette(arr, (150, 0, 0), 0.7 * math.exp(-(x - hit) * 2))
            off = int(30 * math.exp(-(x - hit) * 6) * math.sin(x * 60)); arr = np.roll(arr, off, axis=1)
        return flash(arr, t, t0 + hit, 0.18, (255, 40, 40), 0.8)
    if kind == "hurt_cu":
        x = t - t0
        img = shot_kayra(t, "forest_tree_blur", 1.55, 880, expr="scared", speak=kw.get("speak"), tears=True, look=(0, 6), t0=t0,
                         shake=8 * math.exp(-x * 2.5), bgcy=1350)
        img = rotate_frame(img, 7)
        img = Image.fromarray(vignette(rgb(img), (110, 0, 10), 0.45 + 0.1 * math.sin(t * 8))).convert("RGBA")
        hud(img, t, hud_on(t))
        caption(img, t)
        return rgb(img)
    if kind == "critical":
        img = shot_kayra(t, "forest_tree_blur", 1.5, 860, expr="scared", tears=True, look=(18, -6), shake=5, bgcy=1300)
        img = rotate_frame(img, 7)
        img = Image.fromarray(vignette(rgb(img), (120, 0, 10), 0.55 + 0.15 * math.sin(t * 9))).convert("RGBA")
        hud(img, t)
        panel(img, t, "S01b", "⚠  UYARI  ⚠", RED, lstart("S01b") - 0.1, M("drink") - 0.05, text="Uyarı. Can kritik.", size=54, y=1080)
        return rgb(img)
    if kind == "potion_cu":
        x = t - t0
        img = bgview(BG["forest_tree_blur"], 1.15, 760, 1350)
        img = tint(img, (40, 0, 10), 0.35)
        ps = 2.3
        pt = potion(ps)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        cy = 900 - 160 * sstep(0, 1.6, x)
        gd.ellipse([540 - 260, cy - 200, 540 + 260, cy + 320], fill=(255, 50, 70, int(110 + 50 * math.sin(t * 7))))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
        img.alpha_composite(pt, (int(540 - pt.width / 2), int(cy - pt.height / 2)))
        hud(img, t, hud_on(t)); caption(img, t)
        return rgb(img)
    if kind == "heal":
        x = t - t0
        img = shot_kayra(t, "forest_tree_blur", 1.05, 1180, expr="neutral" if x > 0.6 else "tired", t0=t0, eyes_closed=1 - sstep(0.3, 0.6, x), bgcy=1350)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.ellipse([140, 300, 940, 1500], fill=(90, 255, 140, int(90 * math.exp(-x * 1.6))))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(80)))
        particles(img, t, t0 + 0.1, 540, 1240, GREEN, 30, 1.6, 300, 420, seed=3, plus=True)
        pop_number(img, t, t0 + 0.25, "+47", GREEN, 760, 900, 100, 1.0)
        hud(img, t, hud_on(t))
        panel(img, t, "S05", "◆  SİSTEM  ◆", (90, 255, 150), lstart("S05") - 0.15, M("read") - 0.05, size=50, y=620, h=220)
        return rgb(img)
    if kind == "wolf_crouch":
        x = t - t0
        img = bgview(BG["forest_blur"], 1.15, 650, 1300)
        moon(img, t, 830, 600)
        wolf_at(img, 600 + 60 * sstep(0, 1.2, x), 1320, "crouch", "snarl", "yellow", 1.05)
        hud(img, t, hud_on(t)); caption(img, t, 640)
        arr = rgb(img).astype(np.float32); g = arr.mean(axis=2, keepdims=True)
        arr = arr * 0.55 + g * 0.45   # time slows: colours drain
        return np.clip(arr, 0, 255).astype(np.uint8)
    if kind == "strike":
        x = t - t0
        img = bgview(BG["forest"], 1.08, 650, 1400)
        moon(img, t, 830, 600)
        hitt = 0.35
        xs = hitstop(x, hitt, 0.12)
        kx = 300 + 170 * sstep(0, hitt, xs)
        if xs < 0.22: kayra_full(img, t, kx, 1300, 0.55, "run_a" if int(xs / 0.08) % 2 == 0 else "run_b", "angry", "stick", run=1 if int(xs / 0.08) % 2 == 0 else -1, bob=abs(math.sin(xs * 39)) * 14)
        else: kayra_full(img, t, kx, 1300, 0.55, "fist_up" if xs < hitt - 0.02 else "reach", "angry", "stick")
        smear(img, t, t0 + hitt - 0.02, int(kx + 40), 1300 - 560, 260, -130, 20, 0.2)
        if xs < hitt:
            wolf_at(img, 940 - 140 * sstep(0, hitt, xs), 1300, "lunge", "open", "yellow", 0.62, dy=-40)
        elif x < 0.95:
            kb = sstep(hitt + 0.12, hitt + 0.45, x)
            wolf_at(img, 800 + 150 * kb, 1300, "hurt", "open", "squint", 0.62, dy=-60 * math.sin(kb * math.pi), rot=-35 * kb)
        else:  # dissolves into light
            a = 1 - sstep(0.95, 1.4, x)
            if a > 0: wolf_at(img, 940, 1300, "hurt", "open", "squint", 0.62, alpha=a)
            particles(img, t, t0 + 0.95, 920, 1150, (190, 230, 255), 40, 0.7, 200, 300, seed=7)
        pop_number(img, t, t0 + hitt, "KRİTİK!", (255, 214, 90), 560, 600, 80, 1.0)
        pop_number(img, t, t0 + hitt + 0.15, "24", (255, 255, 255), 860, 860, 110, 0.9)
        hud(img, t, hud_on(t))
        arr = rgb(img)
        if hitt <= x < hitt + 0.25: arr = np.roll(arr, int(20 * math.sin(x * 70)), axis=0)
        return flash(arr, t, t0 + hitt, 0.15, (255, 255, 230), 0.9)
    if kind == "win":
        x = t - t0
        img = shot_kayra(t, "forest_blur", 1.0, 1180, expr="smug" if t > w0("S07", 2) else "tired", pose="sword_low", sword="stick", t0=t0)
        lv_t = w0("S07", 2)
        if t >= lv_t - 0.05:   # level-up burst behind the panel
            k = sstep(lv_t - 0.05, lv_t + 0.3, t) * (1 - sstep(lv_t + 1.6, lv_t + 2.4, t))
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
            for r in range(16):
                a = r / 16 * 2 * math.pi + t * 0.6
                gd.polygon([(540, 1000), (540 + math.cos(a - 0.07) * 1100, 1000 + math.sin(a - 0.07) * 1100), (540 + math.cos(a + 0.07) * 1100, 1000 + math.sin(a + 0.07) * 1100)], fill=(255, 214, 90, int(90 * k)))
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(6)))
            particles(img, t, lv_t, 540, 1350, (255, 220, 120), 30, 1.5, 320, 700, seed=9)
        ents = []
        if t >= lstart("S06") - 0.05: ents.append((reveal("S06", t, toks("S06", "Kurt yenildi. +40 tecrübe puanı.")), (240, 244, 255, 255), 44))
        if t >= lstart("S07") - 0.05: ents.append((reveal("S07", t, toks("S07", "Seviye atladın. Seviye: 2")), (255, 214, 90, 255), 52))
        draw_panel(img, t, PANEL_Y, GOLDC if t >= lstart("S07") else BLUE, "◆  SEVİYE ATLADIN  ◆" if t >= lv_t else "◆  SİSTEM  ◆", ents, t0 + 0.05, M("loot") - 0.05, h=300)
        hud(img, t, hud_on(t))
        return rgb(img)
    if kind == "loot":
        x = t - t0
        img = bgview(BG["forest"], 1.25, 650, 1500)
        sw = sword_ground(1.1)
        beam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); bd = ImageDraw.Draw(beam)
        ba = sstep(0, 0.4, x)
        for k in range(10):
            bd.rectangle([500 - k * 12, 0, 580 + k * 12, 1150], fill=(200, 220, 255, int(14 * ba)))
        img.alpha_composite(beam.filter(ImageFilter.GaussianBlur(16)))
        img.alpha_composite(sw, (int(540 - sw.width / 2), 1000))
        particles(img, t, t0 + 0.2, 540, 1150, (220, 235, 255), 20, 1.6, 140, 380, seed=4)
        ents = []
        if t >= lstart("S08") - 0.05:
            ents.append((reveal("S08", t, toks("S08")), (240, 244, 255, 255), 46))
            if t >= w0("S08", 3): ents.append(("Hasar: 8   •   Nitelik: Sıradan", (180, 190, 205, 255), 32))
        draw_panel(img, t, PANEL_Y, (200, 210, 230), "◆  EŞYA  ◆", ents, lstart("S08") - 0.15, M("smirk") - 0.05, h=260)
        hud(img, t, hud_on(t))
        return rgb(img)
    if kind == "moon":
        x = t - t0
        cy = 1250 - 250 * sstep(0, 1.5, x)
        img = bgview(BG["forest"], 1.05, 648, cy)
        moon(img, t, 640, 640 + (1250 - cy) * 0.6, 110)
        red = sstep(M("moon") + 0.6, M("moon") + 2.4, t)
        img = tint(img, (120, 0, 10), 0.28 * red)
        ents = []
        if t >= lstart("S09") - 0.05: ents.append((reveal("S09", t, toks("S09")), (255, 200, 200, 255), 46))
        if t >= lstart("S10") - 0.05: ents.append((reveal("S10", t, toks("S10", "Canavarların gücü... 3 katına çıktı.")), (255, 120, 120, 255), 46))
        draw_panel(img, t, 1000, RED, "⚠  GECE ETKİNLİĞİ  ⚠", ents, lstart("S09") - 0.15, M("howl") - 0.05, h=330)
        hud(img, t, hud_on(t))
        arr = rgb(img)
        if 0 <= t - w0("S09", 3) < 0.25: arr = glitch(arr, 0.7, rnd)
        return arr
    if kind == "howl":
        x = t - t0
        img = shot_kayra(t, "forest_blur", 1.5, 880, expr="scared", speak="K10", sword=True, pose="sword_low", look=(int(16 * math.sin(x * 2)), -8), t0=t0)
        img = tint(img, (140, 0, 10), 0.25)
        hud(img, t, hud_on(t)); caption(img, t)
        return rgb(img)
    if kind == "pack":
        x = t - t0
        img = bgview(BG["forest_bushes"], 1.0 + 0.1 * x / 4)
        img = tint(img, (90, 0, 0), 0.3)
        rr = random.Random(21)
        d = ImageDraw.Draw(img)
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        pts = []
        for k in range(34):
            ex, ey = rr.uniform(90, 990), rr.uniform(700, 1500); app = rr.uniform(0, 2.4)
            pts.append((ex, ey, app, rr.uniform(0.6, 1.1)))
        for ex, ey, app, s in pts:
            a = sstep(app, app + 0.3, x)
            if a <= 0: continue
            gd.ellipse([ex - 50 * s, ey - 28 * s, ex + 50 * s, ey + 28 * s], fill=(255, 30, 30, int(90 * a)))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(18)))
        for ex, ey, app, s in pts:
            a = sstep(app, app + 0.3, x)
            if a <= 0: continue
            for sx in (-1, 1):
                cx = ex + sx * 26 * s
                d.polygon([(cx - 16 * s, ey), (cx, ey - 7 * s), (cx + 16 * s, ey), (cx, ey + 7 * s)], fill=(255, 70, 60, int(255 * a)))
        hud(img, t, hud_on(t)); caption(img, t)
        k = sstep(M("end") - 0.6, M("end"), t)
        return (rgb(img).astype(np.float32) * (1 - k)).astype(np.uint8)
    if kind == "end":
        img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img)
        a = sstep(t0 + 0.2, t0 + 0.8, t); c = lambda col, k=a: tuple(int(v * k) for v in col)
        d.text((W / 2, 800), "BÖLÜM 2", font=fnt(FB, 96), fill=c((240, 240, 240)), anchor="mm")
        d.text((W / 2, 910), "Kayra Kızıl Ay'ı atlatabilecek mi?", font=fnt(FI, 46), fill=c((255, 110, 100)), anchor="mm")
        b = sstep(t0 + 1.0, t0 + 1.6, t)
        d.text((W / 2, 1070), "Bölüm 3 yarın 21:00'de", font=fnt(FB, 40), fill=c((180, 210, 255), b), anchor="mm")
        d.text((W / 2, 1140), "Takip et, kaçırma.", font=fnt(FB, 40), fill=c((180, 210, 255), b), anchor="mm")
        return np.asarray(img)
    return np.zeros((H, W, 3), np.uint8)

def render_scene(name):
    global STREAM
    a, b = [(x, y) for n, x, y in SCENES if n == name][0]
    n0, n1 = round(MARKS[a] * FPS), round(MARKS[b] * FPS)
    if name == "recap": STREAM = Ep1Stream()
    os.makedirs("render", exist_ok=True)
    out, tmp = f"render/{name}.mp4", f"render/{name}.tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for n in range(n0, n1):
        p.stdin.write(np.ascontiguousarray(frame_at(n / FPS)).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)
    STREAM = None
    print("rendered", name, n1 - n0, "frames", flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "still":
        for s in sys.argv[2:]:
            t = float(s); Image.fromarray(frame_at(t)).save(f"out/s_{t:06.2f}.png")
    elif sys.argv[1] == "scene":
        for n in sys.argv[2:]: render_scene(n)
    elif sys.argv[1] == "shots":
        for t, k, kw in SHOTS: print(f"{t:7.2f}  {k}  {kw}")
