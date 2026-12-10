import sys, time
import numpy as np

RAMP = " .,:;+=*xX#%@"
WIN = (1280, 720)
TEXEL = 3.0          # screen pixels per noise texel

PALETTES = {
    "orion":   [(.04, .04, .32), (.45, .10, .70), (.95, .25, .55), (1.0, .62, .35)],
    "pillars": [(.02, .14, .24), (.10, .50, .55), (.90, .55, .20), (1.0, .86, .50)],
    "toxic":   [(.00, .10, .10), (.05, .50, .35), (.30, .90, .40), (.80, 1.0, .60)],
    "grunge":  [(.20, .00, .15), (.70, .05, .40), (.10, .70, .35), (.95, .20, .20)],
}


# ------------------------------------------------------------------ noise
def make_tex(n, beta, seed):
    """Periodic 1/f^beta noise in [0,1] (smooth, cloud-like)."""
    rng = np.random.default_rng(seed)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n)))
    f[0, 0] = 1
    spec = np.fft.fft2(rng.standard_normal((n, n))) / f ** beta
    spec[0, 0] = 0
    t = np.fft.ifft2(spec).real
    return np.clip((t - t.mean()) / (3 * t.std()) + 0.5, 0, 1).astype(np.float32)


def sample(tex, X, Y):
    """Periodic bilinear lookup."""
    n = tex.shape[0]
    x0, y0 = np.floor(X).astype(int), np.floor(Y).astype(int)
    fx, fy = (X - x0).astype(np.float32), (Y - y0).astype(np.float32)
    x0, y0 = x0 % n, y0 % n
    x1, y1 = (x0 + 1) % n, (y0 + 1) % n
    top = tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx
    bot = tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx
    return top * (1 - fy) + bot * fy


class Nebula:
    def __init__(self):
        self.A = make_tex(512, 2.2, 1)     # base cloud
        self.B = make_tex(512, 1.6, 2)     # fine detail
        self.W1 = make_tex(512, 2.6, 3)    # warp fields
        self.W2 = make_tex(512, 2.6, 4)
        self.H = make_tex(512, 2.8, 5)     # colour field
        self.L = make_tex(512, 1.9, 6)     # dust lanes
        self.pal = list(PALETTES)[0]
        self.brightness = 1.0
        self.stars = {}

    def star_layer(self, cols, rows):
        key = (cols, rows)
        if key not in self.stars:
            rng = np.random.default_rng(7)
            b = np.where(rng.random((rows, cols)) < 0.015, rng.random((rows, cols)) ** 2 * 0.5 + 0.1, 0)
            self.stars[key] = (b.astype(np.float32), rng.random((rows, cols)).astype(np.float32) * 6.28)
        return self.stars[key]

    def frame(self, cols, rows, cw, ch, t):
        """-> float image (rows, cols, 3) in 0..1. cw/ch = cell size in screen px."""
        X = (np.arange(cols, dtype=np.float32) * cw / TEXEL)[None, :] + t * 1.5
        Y = (np.arange(rows, dtype=np.float32) * ch / TEXEL)[:, None] + t * 0.6
        X, Y = np.broadcast_arrays(X, Y)

        wx = sample(self.W1, X * 0.5 + t * 3, Y * 0.5 - t * 2) - 0.5          # domain warp
        wy = sample(self.W2, X * 0.5 - t * 2, Y * 0.5 + t * 3) - 0.5
        X2, Y2 = X + wx * 110, Y + wy * 110

        d = 0.65 * sample(self.A, X2 * 0.8 + t * 2, Y2 * 0.8) \
            + 0.35 * sample(self.B, X2 * 2.0, Y2 * 2.0 - t * 3)
        d = np.clip((d - 0.36) * 2.2, 0, 1) ** 1.4
        lanes = np.clip((sample(self.L, X2 * 1.3 + 50, Y2 * 1.3) - 0.55) * 3.2, 0, 1)
        d *= 1 - 0.75 * lanes

        P = np.array(PALETTES[self.pal], np.float32)
        pos = sample(self.H, X2 * 0.75, Y2 * 0.75) * (len(P) - 1) * 0.999
        i0 = np.floor(pos).astype(int)
        f = (pos - i0)[..., None]
        col = P[i0] * (1 - f) + P[i0 + 1] * f
        img = col * d[..., None] * 1.35 + (d ** 5)[..., None] * 0.35            # hot cores go white

        sb, sp = self.star_layer(cols, rows)
        img += (sb * (0.75 + 0.25 * np.sin(t * 3 + sp)))[..., None] * np.array([.9, .95, 1.0], np.float32)
        return np.clip(img * self.brightness, 0, 1)


# ------------------------------------------------------------------ ASCII
def cells(img):
    f = img * 255
    lum = img @ np.array([.299, .587, .114], np.float32)
    lum = np.where(lum < 0.05, 0, lum)
    idx = np.clip((lum ** 0.75 * (len(RAMP) - 1) * 1.15).round().astype(int), 0, len(RAMP) - 1)
    hue = f / np.maximum(f.max(axis=2, keepdims=True), 1)
    q = np.clip((hue * (0.45 + 0.55 * np.clip(lum * 1.5, 0, 1))[..., None] * 5).round().astype(int), 0, 5)
    return idx, q[..., 0] * 36 + q[..., 1] * 6 + q[..., 2]


def rgb_of(code):
    return (code // 36) * 51, (code // 6 % 6) * 51, (code % 6) * 51


# ------------------------------------------------------------------- main
def save_still(path, ascii_mode):
    from PIL import Image, ImageDraw, ImageFont
    neb = Nebula()
    if "--brightness" in sys.argv:
        neb.brightness = float(sys.argv[sys.argv.index("--brightness") + 1])
    if not ascii_mode:
        img = neb.frame(320, 180, 4, 4, 5.0)
        Image.fromarray((img * 255).astype(np.uint8)).resize((1280, 720), Image.BICUBIC).save(path)
    else:
        cw, ch, cols, rows = 8, 16, 160, 45
        idx, code = cells(neb.frame(cols, rows, cw, ch, 5.0))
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
    neb = Nebula()
    ascii_mode, pt, paused = True, 14, False
    names = "dejavusansmono,liberationmono,couriernew,monospace"
    cache = {}
    font = None
    t, last = 0.0, time.time()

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
                if e.key in (pygame.K_q, pygame.K_ESCAPE):
                    return
                elif e.key == pygame.K_a:
                    ascii_mode = not ascii_mode
                elif e.key == pygame.K_c:
                    keys = list(PALETTES)
                    neb.pal = keys[(keys.index(neb.pal) + 1) % len(keys)]
                elif e.key == pygame.K_LEFTBRACKET:
                    neb.brightness = max(round(neb.brightness - 0.1, 2), 0.2)
                elif e.key == pygame.K_RIGHTBRACKET:
                    neb.brightness = min(round(neb.brightness + 0.1, 2), 3.0)
                elif e.key == pygame.K_SPACE:
                    paused = not paused
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    pt = min(pt + 2, 40)
                    load_font()
                elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    pt = max(pt - 2, 6)
                    load_font()
                elif e.key == pygame.K_s:
                    pygame.image.save(screen, "nebula.png")

        now = time.time()
        if not paused:
            t += now - last
        last = now
        w, h = screen.get_size()
        screen.fill((0, 0, 0))

        if ascii_mode:
            cw, ch = font.size("M")[0], font.get_linesize()
            cols, rows = w // cw, h // ch
            idx, code = cells(neb.frame(cols, rows, cw, ch, t))
            blits = []
            for y, x in zip(*np.nonzero(idx)):
                key = (idx[y, x], code[y, x])
                g = cache.get(key)
                if g is None:
                    g = cache[key] = font.render(RAMP[key[0]], True, rgb_of(key[1]))
                blits.append((g, (x * cw, y * ch)))
            screen.blits(blits, False)
        else:
            cols, rows = w // 4, h // 4
            img = (neb.frame(cols, rows, 4, 4, t) * 255).astype(np.uint8)
            surf = pygame.surfarray.make_surface(img.swapaxes(0, 1))
            screen.blit(pygame.transform.smoothscale(surf, (w, h)), (0, 0))

        pygame.display.set_caption(f"nebula [{neb.pal}]  brightness {neb.brightness:.1f}  {clock.get_fps():.0f} fps")
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    if "--save" in sys.argv:
        save_still(sys.argv[sys.argv.index("--save") + 1], "--ascii" in sys.argv)
    else:
        main()
