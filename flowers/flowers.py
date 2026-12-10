import sys, time
import numpy as np

RAMP = " .,:;+=*xX#%@"
WIN = (1280, 720)
CYCLE = 10.0            # seconds per bloom cycle
STAGGER = 1.4           # seconds between each flower starting
POOL = 3500


# ------------------------------------------------------------------ helpers
def sstep(x, a, b):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def hsv(h, s, v):
    h = np.asarray(h, np.float32) % 1.0
    s = np.broadcast_to(np.asarray(s, np.float32), h.shape)
    v = np.broadcast_to(np.asarray(v, np.float32), h.shape)
    i6 = np.floor(h * 6)
    f = h * 6 - i6
    i = i6.astype(int) % 6
    p, q, u = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, u, v])
    g = np.choose(i, [u, v, v, q, p, p])
    b = np.choose(i, [p, p, u, v, v, q])
    return np.stack([r, g, b], -1)


def box_blur(a, r):
    for ax in (0, 1):
        pad = [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)]
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        L = a.shape[ax]
        a = (np.take(c, range(2 * r + 1, 2 * r + 1 + L), axis=ax) - np.take(c, range(0, L), axis=ax)) / (2 * r + 1)
    return a


# ------------------------------------------------------------------- garden
class Flower:
    def __init__(self, i, n, rng):
        self.x = (i + 1) / (n + 1)                    # fraction of screen width
        self.cy = rng.uniform(0.36, 0.52)             # centre height (screen heights from top)
        self.R = rng.uniform(0.085, 0.125)
        self.petals = [7, 8, 6, 9, 7, 8][i % 6]
        self.hue = [0.93, 0.07, 0.52, 0.74, 0.30, 0.16][i % 6]
        self.rot = rng.uniform(0, 6.28)
        self.sway = rng.uniform(0, 6.28)
        self.delay = i * STAGGER

    def phase(self, t):
        return ((t - self.delay) % CYCLE) / CYCLE if t >= self.delay else 0.0

    def openness(self, t):
        ph = self.phase(t)
        return float(sstep(ph, 0.05, 0.30) - sstep(ph, 0.62, 0.90))


class Garden:
    def __init__(self, n=5, seed=3):
        self.rng = np.random.default_rng(seed)
        self.flowers = [Flower(i, n, self.rng) for i in range(n)]
        self.pos = np.zeros((POOL, 2), np.float32)
        self.vel = np.zeros((POOL, 2), np.float32)
        self.life = np.zeros(POOL, np.float32)
        self.maxlife = np.ones(POOL, np.float32)
        self.col = np.ones((POOL, 3), np.float32)
        self.ph = self.rng.random(POOL).astype(np.float32) * 6.28
        self.brightness = 1.0

    def _emit(self, fl, k, asp):
        free = np.flatnonzero(self.life <= 0)[:k]
        k = free.size
        if not k:
            return
        r = self.rng
        a = r.random(k) * 6.28
        d = fl.R * 0.6 * np.sqrt(r.random(k))
        self.pos[free, 0] = fl.x * asp + np.cos(a) * d
        self.pos[free, 1] = fl.cy + np.sin(a) * d
        sp = 0.04 + 0.13 * r.random(k)
        self.vel[free, 0] = np.cos(a) * sp
        self.vel[free, 1] = np.sin(a) * sp - (0.03 + 0.09 * r.random(k))
        life = 2.5 + 3.0 * r.random(k)
        self.life[free] = self.maxlife[free] = life
        hue = fl.hue + r.uniform(-0.12, 0.30, k)                # each flower sheds mixed colours
        self.col[free] = hsv(hue, 0.5 + 0.45 * r.random(k), 1.0)

    def update(self, dt, t, asp):
        dt = min(dt, 0.05)
        for fl in self.flowers:
            if 0.30 < fl.phase(t) < 0.62:
                self._emit(fl, self.rng.poisson(140 * dt), asp)
        alive = self.life > 0
        p, v = self.pos[alive], self.vel[alive]
        v[:, 0] += 0.06 * np.sin(p[:, 1] * 11 + t * 1.1 + self.ph[alive]) * dt
        v *= 1 - 0.55 * dt                                       # drag
        self.pos[alive] = p + v * dt
        self.vel[alive] = v
        self.life[alive] -= dt

    def render(self, cols, rows, cw, ch, t, soft):
        ux, uy = cw / (rows * ch), 1.0 / rows                    # u-units per column / row
        asp = cols * ux
        y = ((np.arange(rows) + .5) / rows)[:, None, None]
        img = np.concatenate([0.010 + 0.05 * y ** 3, 0.008 + 0.02 * y ** 3, 0.04 + 0.07 * y ** 2], 2)
        img = np.broadcast_to(img, (rows, cols, 3)).astype(np.float32).copy()

        for fl in self.flowers:
            o = fl.openness(t)
            cx, cy = fl.x * asp, fl.cy

            # stem (bows gently, rooted at the bottom)
            j0 = max(int(cy / uy), 0)
            i0, i1 = max(int((cx - 0.07) / ux), 0), min(int((cx + 0.07) / ux) + 1, cols)
            if j0 < rows and i1 > i0:
                Y = (np.arange(j0, rows) + .5) * uy - cy
                k = np.clip(Y / (1 - cy), 0, 1)
                off = 0.04 * np.sin(np.pi * k) * np.sin(fl.sway + 0.6 * t)
                dx = np.abs((np.arange(i0, i1) + .5)[None, :] * ux - cx - off[:, None])
                m = np.clip((0.0055 - dx) / 0.003, 0, 1)
                img[j0:rows, i0:i1] += m[..., None] * np.array([0.10, 0.70, 0.30], np.float32) * (0.65 + 0.35 * k)[:, None, None]

            # flower head, computed only inside its bounding box
            Rm = fl.R + 0.14                                     # big enough that the halo fades out inside the box
            i0, i1 = max(int((cx - Rm) / ux), 0), min(int((cx + Rm) / ux) + 1, cols)
            j0, j1 = max(int((cy - Rm) / uy), 0), min(int((cy + Rm) / uy) + 1, rows)
            if i1 <= i0 or j1 <= j0:
                continue
            X, Y = np.meshgrid((np.arange(i0, i1) + .5) * ux - cx, (np.arange(j0, j1) + .5) * uy - cy)
            dist = np.hypot(X, Y)
            ang = np.arctan2(Y, X) - fl.rot - t * 0.05
            prof = np.abs(np.cos(fl.petals * ang / 2)) ** 0.65
            Rt = fl.R * (0.32 + 0.68 * o) * ((1 - o) + o * (0.25 + 0.75 * prof))
            m = np.clip((Rt - dist) / 0.007, 0, 1)
            tr = np.clip(dist / np.maximum(Rt, 1e-4), 0, 1)
            hue = fl.hue + 0.14 * tr + 0.04 * np.cos(fl.petals * ang)
            col = hsv(hue, 0.92 - 0.55 * np.exp(-tr * 5), 0.62 + 0.38 * tr) * (0.75 + 0.25 * prof)[..., None]
            core = np.exp(-(dist / (0.016 + 0.012 * o)) ** 2) * (0.45 + 0.55 * o)
            halo = np.exp(-np.maximum(dist - Rt, 0) / 0.035) * (0.16 + 0.26 * o) * (1 - m)
            hcol = hsv(np.full(dist.shape, fl.hue + 0.07), 0.8, 1.0)
            sl = img[j0:j1, i0:i1]
            sl[:] = sl * (1 - m[..., None]) + col * m[..., None] \
                + core[..., None] * np.array([1.0, 0.88, 0.45], np.float32) + halo[..., None] * hcol

        # particles
        a = self.life > 0
        if a.any():
            px = (self.pos[a, 0] / ux).astype(int)
            py = (self.pos[a, 1] / uy).astype(int)
            ok = (px >= 0) & (px < cols) & (py >= 0) & (py < rows)
            b = (self.life[a] / self.maxlife[a]) ** 0.6 * (0.7 + 0.3 * np.sin(t * 9 + self.ph[a]))
            layer = np.zeros((rows, cols, 3), np.float32)
            np.add.at(layer, (py[ok], px[ok]), self.col[a][ok] * b[ok, None])
            img += box_blur(box_blur(layer, 1), 1) * 20 if soft else layer * 1.4

        if soft:                                                 # bloom
            glow = box_blur(box_blur(np.maximum(img - 0.55, 0)[::2, ::2], 3), 3)
            img += np.repeat(np.repeat(glow, 2, 0), 2, 1)[:rows, :cols] * 0.7
        return np.clip(img * self.brightness, 0, 1)


# -------------------------------------------------------------------- ASCII
def cells(img):
    f = img * 255
    lum = img.max(axis=2)                      # colour value, so blue/purple read as bright as yellow
    lum = np.where(lum < 0.16, 0, lum)         # drop the faint halo so petals stay crisp
    idx = np.clip((lum ** 0.75 * (len(RAMP) - 1) * 1.15).round().astype(int), 0, len(RAMP) - 1)
    hue = f / np.maximum(f.max(axis=2, keepdims=True), 1)
    q = np.clip((hue * (0.5 + 0.5 * np.clip(lum * 1.5, 0, 1))[..., None] * 5).round().astype(int), 0, 5)
    return idx, q[..., 0] * 36 + q[..., 1] * 6 + q[..., 2]


def rgb_of(code):
    return (code // 36) * 51, (code // 6 % 6) * 51, (code % 6) * 51


# --------------------------------------------------------------------- main
def arg(name, default):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def save_still(path, ascii_mode):
    from PIL import Image, ImageDraw, ImageFont
    g = Garden()
    g.brightness = arg("--brightness", 1.0)
    cw, ch, cols, rows = (8, 16, 160, 45) if ascii_mode else (4, 4, 320, 180)
    t_end, dt, t = arg("--t", 5.5), 1 / 30, 0.0
    while t < t_end:
        g.update(dt, t, cols * cw / (rows * ch))
        t += dt
    img = g.render(cols, rows, cw, ch, t, soft=not ascii_mode)
    if not ascii_mode:
        Image.fromarray((img * 255).astype(np.uint8)).resize((1280, 720), Image.BICUBIC).save(path)
    else:
        idx, code = cells(img)
        out = Image.new("RGB", (cols * cw, rows * ch))
        d = ImageDraw.Draw(out)
        try:
            font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 14)
        except OSError:
            font = ImageFont.load_default()
        for y, x in zip(*np.nonzero(idx)):
            d.text((x * cw, y * ch), RAMP[idx[y, x]], font=font, fill=rgb_of(code[y, x]))
        out.save(path)
    print("saved", path)


def main():
    import pygame
    pygame.init()
    screen = pygame.display.set_mode(WIN, pygame.RESIZABLE)
    clock = pygame.time.Clock()
    garden = Garden()
    ascii_mode, pt, paused, t = True, 14, False, 0.0
    names = "dejavusansmono,liberationmono,couriernew,monospace"
    cache = {}
    font = None

    def load_font():
        nonlocal font
        font = pygame.font.SysFont(names, pt, bold=True)
        cache.clear()

    load_font()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.KEYDOWN:
                k = e.key
                if k in (pygame.K_q, pygame.K_ESCAPE):
                    return
                elif k == pygame.K_a:
                    ascii_mode = not ascii_mode
                elif k == pygame.K_SPACE:
                    paused = not paused
                elif k == pygame.K_r:
                    garden, t = Garden(), 0.0
                elif k == pygame.K_LEFTBRACKET:
                    garden.brightness = max(round(garden.brightness - 0.1, 2), 0.2)
                elif k == pygame.K_RIGHTBRACKET:
                    garden.brightness = min(round(garden.brightness + 0.1, 2), 3.0)
                elif k in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    pt = min(pt + 2, 40)
                    load_font()
                elif k in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    pt = max(pt - 2, 6)
                    load_font()
                elif k == pygame.K_s:
                    pygame.image.save(screen, "flowers.png")

        dt = clock.get_time() / 1000
        w, h = screen.get_size()
        if ascii_mode:
            cw, ch = font.size("M")[0], font.get_linesize()
            cols, rows, soft = w // cw, h // ch, False
        else:
            cw = ch = 4
            cols, rows, soft = w // 4, h // 4, True
        if not paused:
            t += dt
            garden.update(dt, t, cols * cw / (rows * ch))
        img = garden.render(cols, rows, cw, ch, t, soft)

        screen.fill((0, 0, 0))
        if ascii_mode:
            idx, code = cells(img)
            blits = []
            for y, x in zip(*np.nonzero(idx)):
                key = (idx[y, x], code[y, x])
                g = cache.get(key)
                if g is None:
                    g = cache[key] = font.render(RAMP[key[0]], True, rgb_of(key[1]))
                blits.append((g, (x * cw, y * ch)))
            screen.blits(blits, False)
        else:
            surf = pygame.surfarray.make_surface((img * 255).astype(np.uint8).swapaxes(0, 1))
            screen.blit(pygame.transform.smoothscale(surf, (w, h)), (0, 0))

        pygame.display.set_caption(f"flowers  brightness {garden.brightness:.1f}  {clock.get_fps():.0f} fps")
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    if "--save" in sys.argv:
        save_still(sys.argv[sys.argv.index("--save") + 1], "--ascii" in sys.argv)
    else:
        main()
