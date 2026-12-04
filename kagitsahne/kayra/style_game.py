"""Game-world style frame: per-pixel raycast town street with 3D lighting, RPG HUD, first-person hands."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

H, W = 1920, 1080
F, CX, CY, EYE = 1000.0, 540.0, 860.0, 1.7
WALLX = 2.6
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
fnt = lambda s, m=False: ImageFont.truetype(FM if m else FB, s)

def hash2(i, j, s=0.0):
    return np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + s * 74.7) * 43758.5453))[0]

def vnoise(u, v, s=0.0):
    i, j = np.floor(u), np.floor(v)
    fu, fv = u - i, v - j
    fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
    a, b = hash2(i, j, s), hash2(i + 1, j, s)
    c, d = hash2(i, j + 1, s), hash2(i + 1, j + 1, s)
    return (a + (b - a) * fu) + ((c + (d - c) * fu) - (a + (b - a) * fu)) * fv

def fbm(u, v, s=0.0, oct=3):
    r, amp, tot = 0, 1.0, 0
    for o in range(oct):
        r = r + vnoise(u * 2 ** o, v * 2 ** o, s + o) * amp
        tot += amp; amp *= 0.5
    return r / tot

def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def proj(X, Y, Z):
    return CX + X * F / Z, CY - (Y - EYE) * F / Z

# ---------------- world layout ----------------
rnd = random.Random(11)
PLASTER = [(0.78, 0.70, 0.58), (0.70, 0.66, 0.60), (0.82, 0.74, 0.62), (0.66, 0.60, 0.55), (0.74, 0.62, 0.50)]
def make_side(seed):
    r = random.Random(seed)
    segs = []
    z = -2.0
    while z < 75:
        w = r.uniform(3.6, 5.6)
        segs.append(dict(z0=z, w=w, h=r.uniform(4.6, 7.0), col=r.choice(PLASTER), lit=r.random(), seed=r.random() * 100))
        z += w + r.uniform(0.5, 0.9)
    return segs
SIDES = {-1: make_side(1), 1: make_side(2)}
LANT_Z = [5.5, 13.5, 21.5, 29.5, 37.5, 45.5, 53.5]

def window_slots(seg):
    """windows: list of (zl0, zl1, y0, y1, lit)"""
    r = random.Random(int(seg["seed"] * 1000))
    out = []
    w, h = seg["w"], seg["h"]
    n = 2 if w < 4.6 else 3
    for k in range(n):
        zc = w * (k + 0.5) / n
        if k == 0:
            pass
        rows = [(1.25, 2.15)] + ([(3.35, 4.25)] if h > 4.9 else []) + ([(5.2, 5.9)] if h > 6.4 else [])
        for (y0, y1) in rows:
            if k == 0 and y0 < 2:
                continue  # door goes here
            out.append((zc - 0.42, zc + 0.42, y0, y1, r.random() < 0.55))
    return out

# ---------------- sky backdrop ----------------
def sky_backdrop():
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    top, mid, hor = (10, 16, 38), (44, 46, 90), (214, 124, 80)
    for y in range(H):
        t = y / CY
        c = top if t < 0 else None
        if t < 0.55:
            k = t / 0.55; c = tuple(int(a + (b - a) * k) for a, b in zip(top, mid))
        elif t < 1:
            k = (t - 0.55) / 0.45; c = tuple(int(a + (b - a) * k ** 1.5) for a, b in zip(mid, hor))
        else:
            c = hor
        d.line([(0, y), (W, y)], fill=c)
    r = random.Random(3)
    for _ in range(220):
        x, y = r.uniform(0, W), r.uniform(0, CY * 0.6)
        b = r.randint(120, 255); s = r.choice([1, 1, 1, 2])
        d.ellipse([x, y, x + s, y + s], fill=(b, b, min(255, b + 20)))
    # moon + halo
    halo = Image.new("RGB", (W, H)); hd = ImageDraw.Draw(halo)
    hd.ellipse([700, 160, 960, 420], fill=(70, 80, 120))
    halo = halo.filter(ImageFilter.GaussianBlur(50))
    img = Image.fromarray(np.clip(np.asarray(img, np.int16) + np.asarray(halo, np.int16), 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    d.ellipse([780, 240, 880, 340], fill=(236, 232, 214))
    d.ellipse([800, 228, 905, 330], fill=(40, 44, 84))
    # far mountains
    for col, base, amp, step in [((60, 56, 96), 30, 210, 90), ((46, 40, 72), 0, 120, 60)]:
        pts = [(0, CY + 5)]; x = 0
        while x <= W + step:
            pts.append((x, CY - base - r.uniform(0.25, 1) * amp)); x += r.uniform(step * 0.6, step * 1.4)
        pts.append((W, CY + 5)); d.polygon(pts, fill=col)
    # castle at the end of the street
    cc = (32, 26, 46); cx = CX
    d.polygon([(cx - 220, CY), (cx - 90, CY - 60), (cx + 100, CY - 66), (cx + 220, CY)], fill=(38, 32, 52))
    d.rectangle([cx - 80, CY - 170, cx + 80, CY - 60], fill=cc)
    for tx, th in [(-92, 250), (92, 228), (0, 300)]:
        d.rectangle([cx + tx - 22, CY - th, cx + tx + 22, CY - 60], fill=cc)
        d.polygon([(cx + tx - 30, CY - th), (cx + tx, CY - th - 64), (cx + tx + 30, CY - th)], fill=(54, 30, 46))
    for k in range(7):
        d.rectangle([cx - 66 + k * 21, CY - 130, cx - 60 + k * 21, CY - 118], fill=(255, 196, 120))
    d.line([(cx, CY - 364), (cx, CY - 410)], fill=cc, width=3)
    d.polygon([(cx, CY - 410), (cx + 38, CY - 402), (cx, CY - 392)], fill=(150, 30, 40))
    return np.asarray(img).astype(np.float32) / 255

# ---------------- raycast shading ----------------
def render_world():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - CX) / F
    dy = -(yy - CY) / F
    inv = 1.0 / np.sqrt(dx * dx + dy * dy + 1)
    t_g = np.where(dy < -1e-4, EYE / np.maximum(-dy, 1e-4), np.inf)
    t_w = np.where(np.abs(dx) > 1e-4, WALLX / np.maximum(np.abs(dx), 1e-4), np.inf)
    side = np.sign(dx)
    Yw = EYE + dy * t_w
    Zw = t_w

    # wall segment lookup
    seg_idx = np.zeros((H, W), np.int32); Zl = np.zeros((H, W), np.float32)
    segw = np.zeros((H, W), np.float32); segh = np.zeros((H, W), np.float32)
    segc = np.zeros((H, W, 3), np.float32); segs_seed = np.zeros((H, W), np.float32)
    for s in (-1, 1):
        segs = SIDES[s]
        starts = np.array([g["z0"] for g in segs]); m = side == s
        idx = np.clip(np.searchsorted(starts, Zw[m], "right") - 1, 0, len(segs) - 1)
        seg_idx[m] = idx + (0 if s < 0 else 1000)
        Zl[m] = Zw[m] - starts[idx]
        segw[m] = np.array([g["w"] for g in segs])[idx]
        segh[m] = np.array([g["h"] for g in segs])[idx]
        segc[m] = np.array([g["col"] for g in segs])[idx]
        segs_seed[m] = np.array([g["seed"] for g in segs])[idx]
    in_gap = Zl > segw
    wall_ok = (Yw >= 0) & (Zw < 72) & np.isfinite(t_w)
    eave = wall_ok & ~in_gap & (Yw >= segh) & (Yw < segh + 0.55)
    wall = wall_ok & ~in_gap & (Yw < segh)
    gap = wall_ok & in_gap & (Yw < segh + 0.3)
    hit_wall = (wall | eave | gap) & (t_w < t_g)
    hit_ground = ~hit_wall & np.isfinite(t_g) & (t_g < 120)
    t = np.where(hit_wall, t_w, np.where(hit_ground, t_g, 200))

    X = dx * t; Y = EYE + dy * t; Z = t
    dist = t / inv

    albedo = np.zeros((H, W, 3), np.float32)
    emis = np.zeros((H, W, 3), np.float32)
    Nx = np.zeros((H, W), np.float32); Ny = np.zeros((H, W), np.float32)
    bump = np.ones((H, W), np.float32)
    spec_k = np.zeros((H, W), np.float32)

    # ---- ground: cobblestones ----
    g = hit_ground
    Xg, Zg = X[g], Z[g]
    rw, rh = 0.30, 0.21
    row = np.floor(Zg / rh)
    u = Xg / rw + 0.5 * (row % 2)
    col = np.floor(u)
    fu, fv = u - col, Zg / rh - row
    e = np.minimum(np.minimum(fu, 1 - fu) * rw, np.minimum(fv, 1 - fv) * rh)
    jitter = fbm(Xg * 9, Zg * 9, 5, 2) * 0.03
    e = e + jitter - 0.015
    fade = np.clip(1.6 - t[g] / 9.0, 0, 1)
    mortar = 1 - sstep(0.0, 0.018, e) * 1.0
    dome = sstep(0.0, 0.06, e)
    tint = hash2(col, row, 3.0)
    base = np.stack([0.40 + 0.10 * tint, 0.37 + 0.09 * tint, 0.38 + 0.07 * tint], -1)
    base *= (0.85 + 0.3 * fbm(Xg * 3, Zg * 3, 7, 2))[..., None]
    gutter = np.abs(Xg) > 2.25
    base[gutter] *= 0.8
    mort_c = np.array([0.16, 0.14, 0.14])
    m_eff = (mortar * fade)[..., None]
    albedo[g] = base * (1 - m_eff) + mort_c * m_eff
    # pseudo-normal: tilt toward stone center
    tilt = (1 - dome) * 0.55 * fade
    Nx[g] = np.sign(0.5 - fu) * tilt * (np.minimum(fu, 1 - fu) * rw < np.minimum(fv, 1 - fv) * rh)
    Ny[g] = 1.0
    spec_k[g] = 0.55 * dome + 0.15  # wet stones
    puddle = fbm(Xg * 0.8, Zg * 0.35, 9, 3)
    spec_k[g] += 1.2 * sstep(0.58, 0.66, puddle)

    # ---- walls ----
    wm = hit_wall & wall
    Yv, Zv, wv, hv = Y[wm], Zl[wm], segw[wm], segh[wm]
    sd = segs_seed[wm]
    plaster = segc[wm] * (0.82 + 0.28 * fbm(Zv * 2.5 + sd, Yv * 2.5, 2, 3))[..., None]
    alb = plaster.copy()
    # stone foundation
    found = Yv < 0.75
    srow = np.floor(Yv / 0.25); su = (Zv / 0.5) + 0.5 * (srow % 2); scol = np.floor(su)
    se = np.minimum(np.minimum(su - scol, 1 - (su - scol)) * 0.5, np.minimum(Yv / 0.25 - srow, 1 - (Yv / 0.25 - srow)) * 0.25)
    stone = np.stack([0.42, 0.40, 0.42], -1)[None] * (0.8 + 0.3 * hash2(scol, srow, sd)[..., None])
    stone = stone * (0.55 + 0.45 * sstep(0, 0.02, se))[..., None]
    alb[found] = stone[found]
    # timber frame
    beam = 0.16
    tim = np.zeros_like(Yv, bool)
    tim |= (Zv < beam) | (Zv > wv - beam)
    tim |= np.abs(Zv - wv / 2) < beam / 2
    for yb in (0.75, 2.6):
        tim |= np.abs(Yv - yb) < beam / 2
    tim |= Yv > hv - beam * 1.2
    # diagonal braces upper floor
    yr = (Yv - 2.6) / np.maximum(hv - 2.6, 0.1)
    zr = (Zv % (wv / 2)) / (wv / 2)
    tim |= (Yv > 2.6) & ((np.abs(zr - yr) < 0.035) | (np.abs(zr - (1 - yr)) < 0.035))
    wood = np.stack([0.24, 0.15, 0.10], -1)[None] * (0.8 + 0.4 * fbm(Zv * 1.5, Yv * 30, 4, 2))[..., None]
    alb[tim & ~found] = wood[tim & ~found]
    wem = np.zeros_like(alb)
    wspec = np.zeros_like(Yv)
    # windows & doors per segment
    keys = seg_idx[wm]
    for s in (-1, 1):
        for i, seg in enumerate(SIDES[s]):
            k = i + (0 if s < 0 else 1000)
            m = keys == k
            if not m.any():
                continue
            zz, yv2 = Zv[m], Yv[m]
            a_m, e_m, sp_m = alb[m], wem[m], wspec[m]
            for (z0, z1, y0, y1, lit) in window_slots(seg):
                fr = (zz > z0 - 0.08) & (zz < z1 + 0.08) & (yv2 > y0 - 0.08) & (yv2 < y1 + 0.1)
                a_m[fr] = (0.22, 0.14, 0.09)
                gl = (zz > z0) & (zz < z1) & (yv2 > y0) & (yv2 < y1)
                mull = (np.abs(zz - (z0 + z1) / 2) < 0.035) | (np.abs(yv2 - (y0 + y1) / 2) < 0.035)
                if lit:
                    flick = 0.85 + 0.3 * vnoise(zz * 3, yv2 * 3, seg["seed"])
                    e_m[gl & ~mull] = np.stack([1.55, 0.72, 0.28], -1) * flick[gl & ~mull, None]
                    a_m[gl & ~mull] = 0
                else:
                    a_m[gl & ~mull] = (0.06, 0.08, 0.14)
                    sp_m[gl & ~mull] = 1.5
                # sill
                sill = (zz > z0 - 0.14) & (zz < z1 + 0.14) & (yv2 > y0 - 0.16) & (yv2 < y0 - 0.06)
                a_m[sill] = (0.45, 0.42, 0.40)
            # door
            dz0 = seg["w"] / 4 - 0.55; dz1 = dz0 + 1.1
            door = (zz > dz0) & (zz < dz1) & (yv2 < 2.15)
            arch = (zz > dz0 - 0.12) & (zz < dz1 + 0.12) & (yv2 < 2.3)
            a_m[arch & ~door] = (0.38, 0.36, 0.38)
            plank = ((zz - dz0) / 0.18) % 1
            dcol = np.stack([0.30, 0.18, 0.10], -1)[None] * (0.75 + 0.25 * (plank > 0.12))[..., None]
            a_m[door] = dcol[door]
            alb[m], wem[m], wspec[m] = a_m, e_m, sp_m
    albedo[wm] = alb; emis[wm] = wem; spec_k[wm] = wspec
    Nx[wm] = -side[wm]

    # eaves (roof edge seen from below) & alleys
    em_ = hit_wall & eave
    tile = ((Z[em_] / 0.25) % 1 < 0.15)
    ec = np.stack([0.30, 0.13, 0.10], -1)[None] * np.where(tile, 0.6, 1.0)[..., None]
    albedo[em_] = ec * 0.6
    Ny[em_] = -1.0
    gm = hit_wall & gap
    albedo[gm] = (0.05, 0.05, 0.07)
    Nx[gm] = -side[gm]

    # ---- lighting ----
    nrm = np.sqrt(Nx ** 2 + Ny ** 2) + 1e-6
    Nx_, Ny_ = Nx / nrm, Ny / nrm
    light = np.zeros((H, W, 3), np.float32)
    light += np.array([0.10, 0.12, 0.22])  # ambient night
    # moonlight from upper right
    mdir = np.array([-0.45, 0.8, 0.2]); mdir /= np.linalg.norm(mdir)
    light += np.clip(Nx_ * mdir[0] + Ny_ * mdir[1], 0, 1)[..., None] * np.array([0.16, 0.20, 0.36])
    # sky bounce from horizon glow (warm) on far stuff
    lights = []
    for s in (-1, 1):
        for z in LANT_Z:
            lights.append(((s * 2.2, 3.0, z), np.array([1.0, 0.58, 0.26]) * 3.2))
    for s in (-1, 1):
        for seg in SIDES[s]:
            for (z0, z1, y0, y1, lit) in window_slots(seg):
                if lit and y0 < 2:
                    lights.append(((s * 2.45, 1.7, seg["z0"] + (z0 + z1) / 2), np.array([1.0, 0.6, 0.3]) * 0.7))
    vx, vy, vz = dx * inv, dy * inv, inv  # view dir
    spec = np.zeros((H, W), np.float32)
    for (lx, ly, lz), lc in lights:
        Lx, Ly, Lz = lx - X, ly - Y, lz - Z
        d2 = Lx * Lx + Ly * Ly + Lz * Lz
        dl = np.sqrt(d2)
        ndl = np.clip((Nx_ * Lx + Ny_ * Ly) / dl, 0, 1)
        att = 1.0 / (d2 + 1.0)
        light += (ndl * att)[..., None] * lc
        # blinn spec
        hx, hy, hz = Lx / dl - vx, Ly / dl - vy, Lz / dl - vz
        hn = np.sqrt(hx * hx + hy * hy + hz * hz) + 1e-6
        ndh = np.clip((Nx_ * hx + Ny_ * hy) / hn, 0, 1)
        spec += (ndh ** 80) * att * 4.0 * lc.mean()
    col = albedo * light + emis + (spec * spec_k)[..., None] * np.array([1.0, 0.72, 0.45])
    # contact AO at wall/ground seam
    ao_g = hit_ground * (1 - 0.6 * np.exp(-np.maximum(WALLX - np.abs(X), 0) / 0.25))
    col *= np.where(hit_ground, ao_g, 1.0)[..., None]
    ao_w = (hit_wall & wall) * (1 - 0.5 * np.exp(-np.maximum(Y, 0) / 0.3))
    col *= np.where(hit_wall & wall, ao_w, 1.0)[..., None]

    # sky + fog
    sky = sky_backdrop()
    is_sky = ~(hit_wall | hit_ground)
    fogc = np.array([0.20, 0.14, 0.20])
    fog = 1 - np.exp(-dist / 70.0)
    fogc = fogc + np.exp(-((dist - 60) / 25) ** 2)[..., None] * np.array([0.25, 0.12, 0.08])
    # fog brighter near horizon glow
    col = col * (1 - fog[..., None]) + fogc * fog[..., None]
    col[is_sky] = sky[is_sky]
    return col, dict(t=t, X=X, Y=Y, Z=Z, is_sky=is_sky)

# ---------------- props: lanterns, NPCs ----------------
def draw_npc(d, x, yt, yb, w, h, cape):
        body = (26, 24, 32, 255)
        # cape
        d.polygon([(x - w * 0.6, yt + h * 0.18), (x + w * 0.6, yt + h * 0.18), (x + w * 0.75, yt + h * 0.85), (x - w * 0.75, yt + h * 0.85)], fill=(70, 20, 30, 255) if cape else body)
        d.rectangle([x - w * 0.36, yt + h * 0.58, x - w * 0.06, yb], fill=body)
        d.rectangle([x + w * 0.06, yt + h * 0.58, x + w * 0.36, yb], fill=body)
        d.polygon([(x - w * 0.5, yt + h * 0.17), (x + w * 0.5, yt + h * 0.17), (x + w * 0.42, yt + h * 0.6), (x - w * 0.42, yt + h * 0.6)], fill=(60, 64, 80, 255))
        # breastplate highlight (lit by lanterns)
        d.polygon([(x - w * 0.45, yt + h * 0.19), (x - w * 0.05, yt + h * 0.19), (x - w * 0.12, yt + h * 0.5), (x - w * 0.4, yt + h * 0.45)], fill=(170, 160, 170, 255))
        d.line([(x - w * 0.5, yt + h * 0.2), (x - w * 0.42, yt + h * 0.58)], fill=(255, 190, 120, 255), width=max(2, int(w * 0.06)))
        d.line([(x + w * 0.5, yt + h * 0.2), (x + w * 0.42, yt + h * 0.58)], fill=(255, 170, 100, 255), width=max(2, int(w * 0.06)))
        # pauldrons
        d.ellipse([x - w * 0.72, yt + h * 0.13, x - w * 0.28, yt + h * 0.27], fill=(140, 140, 160, 255))
        d.ellipse([x + w * 0.28, yt + h * 0.13, x + w * 0.72, yt + h * 0.27], fill=(110, 110, 130, 255))
        # helmet
        d.ellipse([x - w * 0.3, yt, x + w * 0.3, yt + h * 0.17], fill=(120, 120, 140, 255))
        d.rectangle([x - w * 0.22, yt + h * 0.07, x + w * 0.22, yt + h * 0.09], fill=(10, 10, 14, 255))
        # weapon
        d.line([(x + w * 0.75, yt - h * 0.12), (x + w * 0.75, yb)], fill=(170, 170, 190, 255), width=max(2, int(w * 0.07)))
        d.polygon([(x + w * 0.75, yt - h * 0.22), (x + w * 0.66, yt - h * 0.1), (x + w * 0.84, yt - h * 0.1)], fill=(210, 210, 230, 255))


def draw_props(img, info, npcs=None, glow_k=0.4):
    S = 2
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    glow = Image.new("RGB", (W, H)); gd = ImageDraw.Draw(glow)
    for s in (-1, 1):
        for z in reversed(LANT_Z):
            bx, by = proj(s * 2.2, 0, z); tx, ty = proj(s * 2.2, 3.25, z)
            w = max(2, 0.08 * F / z)
            d.line([(bx * S, by * S), (tx * S, ty * S)], fill=(22, 18, 22, 255), width=int(w * S))
            # arm + lantern box
            ax, ay = proj(s * 1.85, 3.25, z)
            d.line([(tx * S, ty * S), (ax * S, ay * S)], fill=(22, 18, 22, 255), width=int(w * S * 0.7))
            lx, ly = proj(s * 1.85, 2.95, z)
            r = 0.17 * F / z
            d.rectangle([(lx - r * 0.75) * S, (ly - r) * S, (lx + r * 0.75) * S, (ly + r) * S], fill=(255, 214, 140, 255), outline=(30, 22, 20, 255), width=max(1, int(r * 0.25 * S)))
            d.polygon([((lx - r) * S, (ly - r) * S), ((lx + r) * S, (ly - r) * S), (lx * S, (ly - r * 1.8) * S)], fill=(30, 22, 20, 255))
            R = 2.2 * F / z
            gd.ellipse([lx - R, ly - R, lx + R, ly + R], fill=(200, 110, 40))
    # NPCs (armored players) with rim light + nameplates
    if npcs is None:
        npcs = [(-1.2, 8.5, "Muhafız", 34, True), (1.15, 11.5, "", 0, False), (1.6, 6.8, "Thorga", 41, False), (-0.3, 17, "", 0, False), (0.5, 24, "", 0, False)]
    tags = []
    for X, Z, name, lv, quest in sorted(npcs, key=lambda n: -n[1]):
        x, yb = proj(X, 0, Z); _, yt = proj(X, 1.9, Z)
        h = yb - yt; w = h * 0.28
        x *= S; yb *= S; yt *= S; h *= S; w *= S
        draw_npc(d, x, yt, yb, w, h, bool(lv))
        if name:
            tags.append((x / S, yt / S, name, lv, quest, Z))
    img_rgba = img.convert("RGBA")
    glow = glow.filter(ImageFilter.GaussianBlur(26))
    arr = np.asarray(img_rgba).astype(np.float32)
    arr[..., :3] += np.asarray(glow).astype(np.float32) * glow_k
    img_rgba = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    img_rgba.alpha_composite(big.resize((W, H), Image.LANCZOS))
    return img_rgba, tags

# ---------------- hands + sword (first person) ----------------
def fp_hands(which="both"):
    S = 2
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = lambda pts: [(x * S, y * S) for x, y in pts]
    rnd = random.Random(5)
    if which in ("both", "right"):
        # --- sword held in right hand, blade up-left ---
        gx, gy = 800, 1640  # grip centre
        ang = math.radians(-128)  # direction of blade from grip
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux
        def pt(a, b):  # a along blade, b across
            return (gx + ux * a + px * b, gy + uy * a + py * b)
        L = 640
        blade = [pt(90, -34), pt(L, -26), pt(L + 30, -6), pt(L - 20, 4), pt(L + 10, 26), pt(90, 34)]
        d.polygon(P(blade), fill=(92, 84, 80, 255))
        d.polygon(P([pt(90, 0), pt(L - 5, -2), pt(L - 20, 4), pt(L + 10, 26), pt(90, 34)]), fill=(126, 118, 112, 255))
        d.line(P([pt(95, 32), pt(L + 5, 24)]), fill=(255, 210, 160, 255), width=4 * S)  # lit edge
        d.line(P([pt(100, 0), pt(L - 30, 0)]), fill=(70, 62, 58, 255), width=5 * S)    # fuller
        for _ in range(110):
            a, b = rnd.uniform(100, L - 10), rnd.uniform(-30, 30)
            r = rnd.uniform(2, 6)
            x, y = pt(a, b)
            d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=rnd.choice([(110, 60, 34, 170), (126, 70, 38, 150), (88, 48, 30, 180)]))
        for a in (230, 380, 500):  # notches
            d.polygon(P([pt(a, -36), pt(a + 14, -18), pt(a + 26, -36)]), fill=(0, 0, 0, 0))
        # guard
        d.polygon(P([pt(70, -110), pt(92, -110), pt(92, 110), pt(70, 110)]), fill=(84, 66, 50, 255))
        d.line(P([pt(81, -105), pt(81, 105)]), fill=(150, 120, 90, 255), width=3 * S)
        # --- bandaged fist around grip ---
        fist_c = (196, 150, 120, 255)
        d.rounded_rectangle([(gx - 120) * S, (gy - 70) * S, (gx + 110) * S, (gy + 150) * S], radius=70 * S, fill=(150, 104, 82, 255))
        d.rounded_rectangle([(gx - 112) * S, (gy - 64) * S, (gx + 100) * S, (gy + 140) * S], radius=64 * S, fill=fist_c)
        for k in range(4):  # finger ridges
            y = gy - 40 + k * 44
            d.arc([(gx - 118) * S, (y - 26) * S, (gx - 30) * S, (y + 26) * S], 90, 270, fill=(140, 96, 76, 255), width=4 * S)
        d.ellipse([(gx - 40) * S, (gy - 100) * S, (gx + 70) * S, (gy - 10) * S], fill=fist_c)  # thumb
        for k in range(7):  # bandage wraps
            y = gy + 20 + k * 26
            d.line([((gx - 110) * S, y * S), ((gx + 105) * S, (y - 14) * S)], fill=(222, 210, 186, 255), width=14 * S)
            d.line([((gx - 110) * S, (y + 7) * S), ((gx + 105) * S, (y - 7) * S)], fill=(170, 156, 136, 255), width=3 * S)
        # sleeve right
        pts = [(gx - 140, H + 10)]
        x = gx - 140
        while x < gx + 160:
            pts.append((x, gy + 170 + rnd.uniform(-25, 25))); x += rnd.uniform(18, 34)
        pts += [(gx + 260, H + 10)]
        d.polygon(P(pts), fill=(84, 64, 48, 255))
    if which in ("both", "left"):
        # --- left hand, open, raised a bit ---
        lx, ly = 250, 1580
        d.polygon(P([(lx - 70, ly + 120), (lx + 80, ly + 110), (lx + 130, H + 10), (lx - 120, H + 10)]), fill=(180, 132, 104, 255))
        d.rounded_rectangle([(lx - 100) * S, (ly - 80) * S, (lx + 110) * S, (ly + 140) * S], radius=70 * S, fill=(150, 104, 82, 255))
        d.rounded_rectangle([(lx - 94) * S, (ly - 74) * S, (lx + 102) * S, (ly + 132) * S], radius=64 * S, fill=(204, 156, 124, 255))
        for i, (fx, fl, fa) in enumerate([(-78, 150, -14), (-28, 185, -4), (22, 175, 4), (66, 140, 12)]):
            f = Image.new("RGBA", (50 * S, (fl + 20) * S), (0, 0, 0, 0))
            fd = ImageDraw.Draw(f)
            fd.rounded_rectangle([0, 0, 48 * S, fl * S], radius=24 * S, fill=(150, 104, 82, 255))
            fd.rounded_rectangle([4, 4, 44 * S, fl * S - 4], radius=22 * S, fill=(208, 160, 128, 255))
            fd.rounded_rectangle([10, 6, 30 * S, 40 * S], radius=12 * S, fill=(236, 196, 166, 255))
            f = f.rotate(-fa, expand=True, resample=Image.BICUBIC)
            im.alpha_composite(f, (int((lx + fx - 22) * S), int((ly - 30 - fl) * S)))
        th = Image.new("RGBA", (56 * S, 160 * S), (0, 0, 0, 0)); td = ImageDraw.Draw(th)
        td.rounded_rectangle([0, 0, 54 * S, 150 * S], radius=27 * S, fill=(150, 104, 82, 255))
        td.rounded_rectangle([4, 4, 50 * S, 146 * S], radius=25 * S, fill=(208, 160, 128, 255))
        th = th.rotate(50, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(th, (int((lx + 50) * S), int((ly - 10) * S)))
        for k in range(5):
            y = ly + 60 + k * 24
            d.line([((lx - 96) * S, y * S), ((lx + 104) * S, (y + 10) * S)], fill=(222, 210, 186, 255), width=13 * S)
            d.line([((lx - 96) * S, (y + 6) * S), ((lx + 104) * S, (y + 16) * S)], fill=(170, 156, 136, 255), width=3 * S)
        pts = [(lx - 150, H + 10)]; x = lx - 150
        while x < lx + 170:
            pts.append((x, ly + 200 + rnd.uniform(-25, 25))); x += rnd.uniform(18, 34)
        pts += [(lx + 190, H + 10)]
        d.polygon(P(pts), fill=(84, 64, 48, 255))
    im = im.resize((W, H), Image.LANCZOS)
    # lighting: warm rim from lanterns ahead, darker toward bottom
    a = np.asarray(im).astype(np.float32)
    alpha = a[..., 3:] / 255
    yy = np.arange(H)[:, None, None].astype(np.float32)
    shade = np.clip(1.15 - (yy - 1300) / 900, 0.45, 1.1)
    rgb = a[..., :3] * shade * np.array([0.92, 0.88, 0.95])
    al = Image.fromarray(a[..., 3].astype(np.uint8))
    er = np.asarray(al.filter(ImageFilter.MinFilter(9))).astype(np.float32) / 255
    rim = np.clip(alpha[..., 0] - er, 0, 1)
    up = np.asarray(al.transform(al.size, Image.AFFINE, (1, 0, 0, 0, 1, 6))).astype(np.float32) / 255
    rim = rim * (alpha[..., 0] > up)  # only top-facing edges
    rgb += rim[..., None] * np.array([255, 170, 90]) * 0.8
    a[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(a.astype(np.uint8))

# ---------------- HUD ----------------
def hud(img, tags):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    gold = (226, 190, 110, 255)
    # nameplates over NPCs
    for x, y, name, lv, quest, Z in tags:
        s = int(max(18, min(30, 260 / Z)))
        f1 = fnt(s)
        label = f"{name}  Sv.{lv}"
        tw = d.textlength(label, font=f1)
        d.text((x - tw / 2 + 2, y - s * 2.2 + 2), label, font=f1, fill=(0, 0, 0, 200))
        d.text((x - tw / 2, y - s * 2.2), label, font=f1, fill=(255, 120, 110, 255) if lv > 30 else (230, 230, 230, 255))
        bw = tw * 0.8
        d.rectangle([x - bw / 2, y - s * 0.8, x + bw / 2, y - s * 0.8 + 6], fill=(30, 0, 0, 220))
        d.rectangle([x - bw / 2, y - s * 0.8, x + bw / 2, y - s * 0.8 + 6], outline=(0, 0, 0, 255))
        d.rectangle([x - bw / 2 + 1, y - s * 0.8 + 1, x + bw / 2 - 1, y - s * 0.8 + 5], fill=(200, 40, 40, 255))
        if quest:
            qf = fnt(int(s * 2.4))
            d.text((x - s * 0.35, y - s * 5.4), "!", font=qf, fill=(255, 214, 60, 255), stroke_width=3, stroke_fill=(60, 30, 0, 255))
    # player frame (top-left)
    x0, y0 = 36, 70
    d.ellipse([x0, y0, x0 + 150, y0 + 150], fill=(16, 18, 28, 230), outline=gold, width=5)
    d.ellipse([x0 + 22, y0 + 18, x0 + 128, y0 + 132], fill=(46, 40, 52, 255))
    d.ellipse([x0 + 52, y0 + 34, x0 + 98, y0 + 80], fill=(196, 150, 120, 255))  # face silhouette
    d.pieslice([x0 + 34, y0 + 78, x0 + 116, y0 + 170], 180, 360, fill=(84, 64, 48, 255))
    d.ellipse([x0 + 104, y0 + 104, x0 + 160, y0 + 160], fill=(30, 22, 10, 255), outline=gold, width=4)
    f = fnt(30); tw = d.textlength("1", font=f)
    d.text((x0 + 132 - tw / 2, y0 + 113), "1", font=f, fill=(255, 230, 160, 255))
    d.text((x0 + 172, y0 + 14), "KAYRA", font=fnt(40), fill=(245, 240, 230, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    d.text((x0 + 340, y0 + 26), "Acemi", font=fnt(24), fill=(170, 170, 180, 255))
    def bar(y, frac, c1, c2, label):
        bx0, bx1 = x0 + 172, x0 + 520
        d.rounded_rectangle([bx0 - 3, y - 3, bx1 + 3, y + 31], 8, fill=(0, 0, 0, 220), outline=(90, 80, 60, 255), width=2)
        wfill = bx0 + (bx1 - bx0) * frac
        for i in range(28):
            c = tuple(int(a + (b - a) * i / 28) for a, b in zip(c1, c2))
            d.line([(bx0, y + i), (wfill, y + i)], fill=c + (255,))
        d.line([(bx0, y + 3), (wfill, y + 3)], fill=(255, 255, 255, 90), width=2)
        tw = d.textlength(label, font=fnt(22, True))
        d.text(((bx0 + bx1) / 2 - tw / 2, y + 2), label, font=fnt(22, True), fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    bar(y0 + 72, 0.35, (240, 70, 70), (130, 16, 24), "35 / 100")
    bar(y0 + 112, 0.12, (90, 150, 255), (20, 40, 140), "6 / 50")
    d.rounded_rectangle([x0 + 172, y0 + 152, x0 + 520, y0 + 160], 3, fill=(0, 0, 0, 200))
    d.text((x0 + 172, y0 + 166), "TP 0 / 100", font=fnt(20, True), fill=(200, 190, 140, 255))
    # minimap (top-right)
    mx, my, mr = W - 140, 170, 105
    mm = Image.new("RGBA", (mr * 2, mr * 2), (0, 0, 0, 0)); md = ImageDraw.Draw(mm)
    md.ellipse([0, 0, mr * 2, mr * 2], fill=(34, 40, 34, 235))
    md.rectangle([mr - 14, 0, mr + 14, mr * 2], fill=(110, 100, 86, 255))
    md.rectangle([0, mr - 50, mr * 2, mr - 34], fill=(110, 100, 86, 255))
    md.rectangle([0, mr + 40, mr * 2, mr + 52], fill=(110, 100, 86, 255))
    for bx, by in [(30, 20), (140, 20), (30, 110), (140, 120), (60, 160), (130, 170)]:
        md.rectangle([bx, by, bx + 34, by + 30], fill=(70, 60, 54, 255))
    md.ellipse([mr - 60, 18, mr - 48, 30], fill=(255, 214, 60, 255))
    md.polygon([(mr, mr - 16), (mr - 11, mr + 12), (mr, mr + 5), (mr + 11, mr + 12)], fill=(255, 255, 255, 255))
    mask = Image.new("L", mm.size, 0); ImageDraw.Draw(mask).ellipse([0, 0, mr * 2, mr * 2], fill=255)
    mm.putalpha(Image.fromarray(np.minimum(np.asarray(mm.getchannel("A")), np.asarray(mask))))
    lay.alpha_composite(mm, (mx - mr, my - mr))
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], outline=gold, width=5)
    d.text((mx - 9, my - mr - 8), "K", font=fnt(24), fill=gold, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    loc = "Başlangıç Kasabası"
    tw = d.textlength(loc, font=fnt(24))
    d.text((mx - tw / 2, my + mr + 12), loc, font=fnt(24), fill=(240, 230, 210, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    # quest tracker
    qx, qy = W - 330, 430
    d.text((qx, qy), "GÖREVLER", font=fnt(24), fill=gold, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    d.text((qx, qy + 36), "◆ Kasabanın çıkışındaki", font=fnt(22), fill=(235, 235, 235, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    d.text((qx + 24, qy + 64), "sandığı bul", font=fnt(22), fill=(235, 235, 235, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    d.text((qx + 24, qy + 96), "0 / 1", font=fnt(20, True), fill=(180, 180, 180, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    # hotbar (bottom)
    n, sz, gapx = 6, 104, 14
    tot = n * sz + (n - 1) * gapx
    bx = (W - tot) / 2; by = H - 160
    d.rounded_rectangle([bx - 18, by - 18, bx + tot + 18, by + sz + 18], 18, fill=(10, 10, 16, 190), outline=(110, 92, 60, 255), width=3)
    for i in range(n):
        x = bx + i * (sz + gapx)
        d.rounded_rectangle([x, by, x + sz, by + sz], 10, fill=(28, 26, 34, 235), outline=gold if i == 0 else (90, 80, 60, 255), width=4 if i == 0 else 2)
        d.text((x + 8, by + 4), str(i + 1), font=fnt(20, True), fill=(200, 200, 200, 255))
        if i == 0:  # rusty sword icon
            d.line([(x + 24, by + 80), (x + 78, by + 26)], fill=(150, 110, 80, 255), width=10)
            d.line([(x + 18, by + 66), (x + 38, by + 86)], fill=(90, 70, 50, 255), width=8)
        else:  # locked
            cx_, cy_ = x + sz / 2, by + sz / 2
            d.rounded_rectangle([cx_ - 16, cy_ - 4, cx_ + 16, cy_ + 22], 4, fill=(70, 70, 80, 255))
            d.arc([cx_ - 12, cy_ - 22, cx_ + 12, cy_ + 6], 180, 360, fill=(70, 70, 80, 255), width=5)
    img.alpha_composite(lay)

# ---------------- post FX ----------------
def post(arr):
    a = arr.astype(np.float32) / 255
    lum = a.mean(axis=2, keepdims=True)
    bright = np.clip(a - 0.78, 0, 1)
    bimg = Image.fromarray((bright * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    bl = np.asarray(bimg.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    bl2 = np.asarray(bimg.filter(ImageFilter.GaussianBlur(30)).resize((W, H), Image.BILINEAR)).astype(np.float32) / 255
    a = a + bl * 0.7 + bl2 * 0.6
    # grade: teal shadows, warm highlights
    lum = a.mean(axis=2, keepdims=True)
    a = a + (1 - np.clip(lum * 2, 0, 1)) * np.array([-0.02, 0.01, 0.04]) + np.clip(lum - 0.5, 0, 1) * np.array([0.05, 0.02, -0.03])
    a = np.where(a < 0.8, a, 0.8 + 0.2 * (1 - np.exp(-(a - 0.8) / 0.2)))  # soft shoulder
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - 0.45 * np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H * 0.46) / (H * 0.62)) ** 2, 0, 1) ** 1.5
    a *= v[..., None]
    a += np.random.default_rng(1).normal(0, 0.012, a.shape[:2])[..., None]
    return np.clip(a * 255, 0, 255).astype(np.uint8)

def embers(img):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    r = random.Random(8)
    for _ in range(40):
        x, y = r.uniform(0, W), r.uniform(300, 1500); s = r.uniform(2, 6)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 190, 110, r.randint(90, 200)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.5)))

if __name__ == "__main__":
    import time; t0 = time.time()
    col, info = render_world()
    base = Image.fromarray(np.clip(col * 255, 0, 255).astype(np.uint8))
    img, tags = draw_props(base, info)
    embers(img)
    img.alpha_composite(fp_hands())
    out = post(np.asarray(img.convert("RGB")))
    img = Image.fromarray(out).convert("RGBA")
    hud(img, tags)
    img.convert("RGB").save("style_game.png")
    print("done", time.time() - t0)
