import sys, time
import numpy as np
from blackhole import trace, disk_texture, star_field, shade

RAMP = " .,:;+=*xX#%@"
WIN = (1280, 720)


def build(cols, rows, cw, ch, tilt):
    try:
        m = trace(cols, rows, tilt, aspect=(cols * cw) / (rows * ch))
    except TypeError:
        sys.exit("Your blackhole.py is out of date - replace it with the newest copy.")
    stars, twk = star_field(m)
    return m, stars * 0.45, twk


def cells(frame):
    """frame (H,W,3) uint8 -> char index grid + colour code grid (0..215)."""
    f = frame.astype(np.float32)
    lum = (f @ np.array([.299, .587, .114], np.float32)) / 255
    lum = np.where(lum < 0.07, 0, lum)                             # no dim blocky halo
    idx = np.clip((lum ** 0.7 * (len(RAMP) - 1)).round().astype(int), 0, len(RAMP) - 1)
    hue = f / np.maximum(f.max(axis=2, keepdims=True), 1)         # keep colour, drop brightness
    col = hue * (0.4 + 0.6 * np.clip(lum * 1.6, 0, 1))[..., None]
    q = np.clip((col * 5).round().astype(int), 0, 5)
    return idx, q[..., 0] * 36 + q[..., 1] * 6 + q[..., 2]


def save_still(path):
    from PIL import Image, ImageDraw, ImageFont
    cw, ch, cols, rows = 8, 16, 160, 45
    m, stars, twk = build(cols, rows, cw, ch, 10)
    idx, code = cells(shade(m, disk_texture(), stars, twk, 0.0))
    img = Image.new("RGB", (cols * cw, rows * ch))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    for y, x in zip(*np.nonzero(idx)):
        c = code[y, x]
        d.text((x * cw, y * ch), RAMP[idx[y, x]], font=font,
               fill=((c // 36) * 51, (c // 6 % 6) * 51, (c % 6) * 51))
    img.save(path)
    print("saved", path)


def main():
    import pygame
    pygame.init()
    screen = pygame.display.set_mode(WIN, pygame.RESIZABLE)
    pygame.display.set_caption("ascii black hole")
    clock = pygame.time.Clock()
    tex = disk_texture()
    pt, tilt = 14, 10.0
    names = "dejavusansmono,liberationmono,couriernew,monospace"
    cache, state = {}, {}

    def rebuild():
        font = pygame.font.SysFont(names, pt, bold=True)
        cw, ch = font.size("M")[0], font.get_linesize()
        w, h = screen.get_size()
        cols, rows = w // cw, h // ch
        screen.fill((0, 0, 0))
        screen.blit(font.render("tracing light rays...", True, (200, 120, 60)), (20, 20))
        pygame.display.flip()
        cache.clear()
        state.update(font=font, cw=cw, ch=ch, size=(w, h),
                     grid=build(cols, rows, cw, ch, tilt))

    rebuild()
    t0 = time.time()
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return
            if e.type == pygame.VIDEORESIZE:
                rebuild()
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_q, pygame.K_ESCAPE):
                    return
                if e.key in (pygame.K_UP, pygame.K_DOWN):
                    tilt = float(np.clip(tilt + (4 if e.key == pygame.K_UP else -4), 0, 85))
                    rebuild()
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    pt = min(pt + 2, 40)
                    rebuild()
                elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    pt = max(pt - 2, 6)
                    rebuild()
                elif e.key == pygame.K_s:
                    pygame.image.save(screen, "blackhole_ascii.png")

        m, stars, twk = state["grid"]
        idx, code = cells(shade(m, tex, stars, twk, time.time() - t0))
        font, cw, ch = state["font"], state["cw"], state["ch"]
        blits = []
        for y, x in zip(*np.nonzero(idx)):
            key = (idx[y, x], code[y, x])
            g = cache.get(key)
            if g is None:
                c = key[1]
                g = cache[key] = font.render(RAMP[key[0]], True,
                                             ((c // 36) * 51, (c // 6 % 6) * 51, (c % 6) * 51))
            blits.append((g, (x * cw, y * ch)))
        screen.fill((0, 0, 0))
        screen.blits(blits, False)
        pygame.display.flip()
        pygame.display.set_caption(f"ascii black hole   {clock.get_fps():.0f} fps   tilt {tilt:.0f}")
        clock.tick(60)


if __name__ == "__main__":
    if "--save" in sys.argv:
        save_still(sys.argv[sys.argv.index("--save") + 1])
    else:
        main()
