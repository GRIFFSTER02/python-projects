"""
Black hole with gravitational lensing + rotating accretion disk.

  pip install numpy pygame pillow
  python3 blackhole.py                 # live window  (UP/DOWN tilt, S screenshot, Q quit)
  python3 blackhole.py --w 640         # sharper (slower to trace)
  python3 blackhole.py --save bh.png   # render one still, no window

How it works: every pixel fires a light ray backwards from the camera and bends
it with the Schwarzschild geodesic  a = -1.5 * rs * h^2 * pos / r^5.
Rays are traced ONCE (disk hits + escape direction). Each frame then just
spins the disk texture and re-shades, which is why it runs in real time.
"""
import argparse, math, time
import numpy as np

RS = 2.0                    # Schwarzschild radius (M = 1)
R_IN, R_OUT = 6.0, 22.0     # accretion disk: ISCO -> outer edge
CAM_DIST = 45.0
FOV = 38.0                  # vertical field of view, degrees
SPIN = 22.0                 # disk animation speed


# ----------------------------------------------------------------- ray tracing
def trace(W, H, tilt_deg, aspect=None):
    aspect = aspect or W / H
    el = math.radians(tilt_deg)
    cam = np.array([math.cos(el), 0, math.sin(el)], np.float32) * CAM_DIST
    fwd = -cam / CAM_DIST
    right = np.cross(fwd, [0, 0, 1.0]).astype(np.float32)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd).astype(np.float32)

    t = math.tan(math.radians(FOV) / 2)
    xs = ((np.arange(W) + .5) / W * 2 - 1) * t * aspect
    ys = (1 - (np.arange(H) + .5) / H * 2) * t
    X, Y = np.meshgrid(xs, ys)
    d = fwd + X[..., None] * right + Y[..., None] * up
    d = (d / np.linalg.norm(d, axis=-1, keepdims=True)).reshape(-1, 3).astype(np.float32)

    n = d.shape[0]
    pos = np.tile(cam, (n, 1))
    vel = d.copy()
    h2 = np.sum(np.cross(pos, vel) ** 2, axis=1)          # conserved

    acc = lambda p, r2, hh: -1.5 * RS * hh[:, None] * p / (r2 ** 2.5)[:, None]

    active = np.ones(n, bool)
    esc = np.zeros(n, bool)
    edir = np.zeros((n, 3), np.float32)
    nh = np.zeros(n, np.int8)
    HR = np.zeros((2, n), np.float32)
    HP = np.zeros((2, n), np.float32)
    HG = np.zeros((2, n), np.float32)

    for _ in range(450):
        idx = np.flatnonzero(active)
        if idx.size == 0:
            break
        p, v, hh = pos[idx], vel[idx], h2[idx]
        r2 = np.einsum('ij,ij->i', p, p)
        ds = np.maximum(0.05 * np.sqrt(r2), 0.04)[:, None]
        a = acc(p, r2, hh)
        pn = p + v * ds + 0.5 * a * ds * ds
        r2n = np.einsum('ij,ij->i', pn, pn)
        vn = v + 0.5 * (a + acc(pn, r2n, hh)) * ds

        # did the ray cross the disk plane (z = 0) this step?
        z0, z1 = p[:, 2], pn[:, 2]
        c = np.flatnonzero(z0 * z1 < 0)
        if c.size:
            tt = (z0[c] / (z0[c] - z1[c]))[:, None]
            hp = p[c] + (pn[c] - p[c]) * tt
            hr = np.hypot(hp[:, 0], hp[:, 1])
            gi = idx[c]
            ok = (hr > R_IN) & (hr < R_OUT) & (nh[gi] < 2)
            if ok.any():
                hp, hr, gi, cc = hp[ok], hr[ok], gi[ok], c[ok]
                k = nh[gi]
                phi = np.arctan2(hp[:, 1], hp[:, 0])
                nv = -vn[cc]
                nv /= np.linalg.norm(nv, axis=1, keepdims=True)
                beta = hr ** -0.5                          # Keplerian orbital speed
                bn = beta * (-np.sin(phi) * nv[:, 0] + np.cos(phi) * nv[:, 1])
                g = np.sqrt(1 - beta ** 2) / (1 - bn) * np.sqrt(1 - RS / hr)
                HR[k, gi], HP[k, gi], HG[k, gi] = hr, phi, g
                nh[gi] += 1

        pos[idx], vel[idx] = pn, vn
        dead = r2n < (1.02 * RS) ** 2
        out = (r2n > 90 ** 2) & (np.einsum('ij,ij->i', pn, vn) > 0)
        if out.any():
            e = idx[out]
            esc[e] = True
            edir[e] = vn[out] / np.linalg.norm(vn[out], axis=1, keepdims=True)
        active[idx[dead | out]] = False

    sh = (H, W)
    return dict(R=HR.reshape(2, *sh), P=HP.reshape(2, *sh), G=HG.reshape(2, *sh),
                esc=esc.reshape(sh), dir=edir.reshape(*sh, 3))


# ------------------------------------------------------------------- textures
def star_field(m, seed=1):
    rng = np.random.default_rng(seed)
    SW, SH, N = 2048, 1024, 7000
    tex = np.zeros((SH, SW, 3), np.float32)
    th = np.arccos(1 - 2 * rng.random(N))                  # uniform on the sphere
    yy = (th / np.pi * SH).astype(int).clip(0, SH - 2)
    xx = (rng.random(N) * SW).astype(int).clip(0, SW - 2)
    b = rng.random(N) ** 5 * 1.4 + 0.25
    tint = np.array([[1, .85, .7], [.75, .88, 1], [1, 1, 1]], np.float32)[rng.integers(0, 3, N)]
    for dy in (0, 1):
        for dx in (0, 1):
            tex[yy + dy, xx + dx] = b[:, None] * tint
    d = m['dir']
    u = ((np.arctan2(d[..., 1], d[..., 0]) / (2 * np.pi) + .5) * SW).astype(int) % SW
    v = (np.arccos(np.clip(d[..., 2], -1, 1)) / np.pi * SH).astype(int).clip(0, SH - 1)
    col = tex[v, u] * m['esc'][..., None]
    return col, rng.random(m['esc'].shape).astype(np.float32) * 6.28


def disk_texture(NP=720, NR=160, seed=2):
    rng = np.random.default_rng(seed)
    fa = np.fft.fftfreq(NP)[:, None]
    fr = np.fft.fftfreq(NR)[None, :]

    def layer(sa, sr):
        n = rng.standard_normal((NP, NR))
        f = np.exp(-2 * np.pi ** 2 * ((sa * fa) ** 2 + (sr * fr) ** 2))
        t = np.fft.ifft2(np.fft.fft2(n) * f).real
        return (t - t.mean()) / t.std()

    t = 0.65 * layer(14, 1.6) + 0.35 * layer(4, 0.8)       # streaky, like gas shearing
    return np.clip(0.75 + 0.38 * t, 0.05, 1.8).astype(np.float32)


# --------------------------------------------------------------------- shading
def box_blur(a, r):
    for ax in (0, 1):
        pad = [(r + 1, r) if i == ax else (0, 0) for i in range(3)]
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        L = a.shape[ax]
        hi = np.take(c, range(2 * r + 1, 2 * r + 1 + L), axis=ax)
        lo = np.take(c, range(0, L), axis=ax)
        a = (hi - lo) / (2 * r + 1)
    return a


def shade(m, tex, stars, twk, t):
    H, W = m['esc'].shape
    img = stars * (0.8 + 0.2 * np.sin(t * 2.5 + twk))[..., None]
    img = img.reshape(-1, 3).copy()
    NP, NR = tex.shape
    for k, weight in ((0, 1.0), (1, 0.7)):                 # primary + lensed image
        R = m['R'][k].ravel()
        idx = np.flatnonzero(R > 0)
        if idx.size == 0:
            continue
        r, phi, g = R[idx], m['P'][k].ravel()[idx], m['G'][k].ravel()[idx]
        ang = (phi - SPIN * r ** -1.5 * t) % (2 * np.pi)   # differential rotation
        ui = (ang / (2 * np.pi) * NP).astype(int) % NP
        vi = ((r - R_IN) / (R_OUT - R_IN) * (NR - 1)).astype(int).clip(0, NR - 1)
        x = r - R_IN
        prof = (R_IN / r) ** 2.3 * (1 - np.exp(-x * 1.4)) * (1 - (x / (R_OUT - R_IN)) ** 2)
        inten = tex[ui, vi] * prof * g ** 3 * weight * 5.0
        T = np.clip((R_IN / r) ** 0.75 * g / 1.1, 0, 1)    # temperature -> colour
        col = np.stack([np.ones_like(T), 0.10 + 0.62 * T ** 1.3, 0.02 + 0.55 * T ** 2.5], 1)
        img[idx] += col * inten[:, None]

    img = (1 - np.exp(-img.reshape(H, W, 3) * 1.15))        # tone map
    bright = np.maximum(img - 0.55, 0)[::4, ::4]
    glow = box_blur(box_blur(bright, 3), 5)
    glow = np.repeat(np.repeat(glow, 4, 0), 4, 1)[:H, :W]
    img = np.clip(img + glow * 0.9, 0, 1)
    return (img ** 0.9 * 255).astype(np.uint8)


# ------------------------------------------------------------------------ main
def build(W, H, tilt):
    m = trace(W, H, tilt)
    stars, twk = star_field(m)
    return m, stars, twk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--w', type=int, default=480, help='trace width (height is 16:9)')
    ap.add_argument('--tilt', type=float, default=12, help='camera elevation above disk, deg')
    ap.add_argument('--save', help='render a still image and exit')
    a = ap.parse_args()
    W, H = a.w, a.w * 9 // 16
    tex = disk_texture()

    if a.save:
        from PIL import Image
        t0 = time.time()
        m, stars, twk = build(W, H, a.tilt)
        Image.fromarray(shade(m, tex, stars, twk, 0.0)).resize((W * 2, H * 2), Image.BICUBIC).save(a.save)
        print(f'saved {a.save} ({time.time() - t0:.1f}s)')
        return

    import pygame
    pygame.init()
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.display.set_caption('black hole')
    font = pygame.font.SysFont(None, 28)
    clock = pygame.time.Clock()

    def rebuild(tilt):
        screen.fill((0, 0, 0))
        screen.blit(font.render('tracing light rays...', True, (200, 120, 60)), (30, 30))
        pygame.display.flip()
        return build(W, H, tilt)

    tilt = a.tilt
    m, stars, twk = rebuild(tilt)
    t0 = time.time()
    running = True
    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key in (pygame.K_q, pygame.K_ESCAPE)):
                running = False
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_UP, pygame.K_DOWN):
                tilt = float(np.clip(tilt + (4 if e.key == pygame.K_UP else -4), 0, 85))
                m, stars, twk = rebuild(tilt)
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_s:
                pygame.image.save(screen, 'blackhole.png')

        frame = shade(m, tex, stars, twk, time.time() - t0)
        surf = pygame.surfarray.make_surface(frame.swapaxes(0, 1))
        screen.blit(pygame.transform.smoothscale(surf, screen.get_size()), (0, 0))
        screen.blit(font.render(f'{clock.get_fps():.0f} fps   tilt {tilt:.0f}', True, (120, 120, 120)), (12, 10))
        pygame.display.flip()
        clock.tick(60)
    pygame.quit()


if __name__ == '__main__':
    main()
