import pygame
import numpy as np
import math
import random
import time

pygame.init()

# ==========================================
# SETTINGS
# ==========================================

WIN = (1280, 720)
screen = pygame.display.set_mode(WIN, pygame.RESIZABLE)
pygame.display.set_caption("ICARUS // THE FALL")

clock = pygame.time.Clock()

FONT_SIZE = 12
RAMP = " .'`^,:;Il!i~+_-?][}{1)(|\\/*tfjrxnuvczXYUJCLQ0OZmwqpdbkhao#MW&8%B@$"

font = pygame.font.SysFont(
    "dejavusansmono,liberationmono,couriernew,monospace",
    FONT_SIZE,
    bold=True
)

CW, CH = font.size("M")
cache = {}

BLACK = (3, 3, 10)
GOLD = (255, 205, 115)
PALE_GOLD = (255, 235, 185)
WING = (225, 190, 145)
WING_DARK = (125, 85, 65)
FEATHER = (245, 215, 170)


def draw_icarus(surface, x, y, width, frame, falling=False):
    figure = pygame.Surface((120, 90), pygame.SRCALPHA)
    flap = math.sin(frame * 4) * 5

    left_wing = [
        (58, 38), (44, 28 + flap), (24, 10 + flap),
        (31, 31), (8, 24), (27, 40), (42, 48)
    ]
    right_wing = [
        (62, 38), (76, 28 - flap), (96, 10 - flap),
        (89, 31), (112, 24), (93, 40), (78, 48)
    ]

    pygame.draw.polygon(figure, WING_DARK, left_wing)
    pygame.draw.polygon(figure, WING_DARK, right_wing)

    # Individual layered feathers and shafts
    for side in (-1, 1):
        for i in range(7):
            offset = i * 5
            if side == -1:
                start = (55 - offset, 38)
                end = (22 - offset * 1.5, 12 + i * 2 + flap)
            else:
                start = (65 + offset, 38)
                end = (98 + offset * 1.5, 12 + i * 2 - flap)

            mid = (
                (start[0] + end[0]) / 2,
                (start[1] + end[1]) / 2 - 3
            )
            feather = [
                start, mid, end,
                (end[0] - side * 3, end[1] + 5),
                (mid[0], mid[1] + 5)
            ]
            colour = FEATHER if i % 2 == 0 else WING
            pygame.draw.polygon(figure, colour, feather)
            pygame.draw.line(figure, WING_DARK, start, end, 1)

    pygame.draw.line(figure, PALE_GOLD, (60, 39), (20, 19), 2)
    pygame.draw.line(figure, PALE_GOLD, (60, 39), (100, 19), 2)

    # Body, chest, head and hair
    pygame.draw.polygon(
        figure, GOLD,
        [(54, 35), (66, 35), (70, 53), (60, 66), (50, 53)]
    )
    pygame.draw.line(figure, PALE_GOLD, (60, 39), (60, 55), 2)
    pygame.draw.circle(figure, PALE_GOLD, (60, 30), 7)
    pygame.draw.polygon(
        figure, (130, 75, 40),
        [(54, 28), (57, 20), (66, 24), (68, 30)]
    )

    # Arms and legs
    pygame.draw.line(figure, GOLD, (55, 62), (47, 76), 3)
    pygame.draw.line(figure, GOLD, (65, 62), (73, 76), 3)
    pygame.draw.line(figure, GOLD, (52, 39), (43, 47), 3)
    pygame.draw.line(figure, GOLD, (68, 39), (77, 47), 3)

    if falling:
        figure = pygame.transform.rotate(figure, -65)

    height = max(10, int(width * 0.75))
    figure = pygame.transform.smoothscale(figure, (width, height))
    surface.blit(figure, (int(x - width / 2), int(y - height / 2)))


def draw_falling_feathers(surface, x, y, t, cols, rows):
    for i in range(18):
        delay = i * 0.13
        age = max(0, t - delay)
        if age <= 0:
            continue

        fx = x + math.sin(age * 2 + i) * age * 1.5
        fy = y + age * 3 + i * 1.5

        if fy < rows - 2:
            pygame.draw.line(
                surface, (220, 180, 130),
                (int(fx), int(fy)),
                (int(fx + 2), int(fy + 3)), 1
            )


def build_scene(cols, rows, t):
    scene = pygame.Surface((cols, rows))

    X, Y = np.meshgrid(
        np.linspace(0, 1, cols),
        np.linspace(0, 1, rows)
    )

    glow = np.exp(-((X - 0.78)**2 + (Y - 0.29)**2) * 8)
    horizon = Y ** 2

    sky = np.zeros((rows, cols, 3), dtype=np.uint8)
    sky[:, :, 0] = np.clip(9 + horizon * 35 + glow * 95, 0, 255)
    sky[:, :, 1] = np.clip(8 + horizon * 14 + glow * 35, 0, 255)
    sky[:, :, 2] = np.clip(24 + horizon * 17 + glow * 12, 0, 255)

    pygame.surfarray.blit_array(scene, sky.transpose(1, 0, 2))

    # Stars
    random.seed(12)
    for _ in range(110):
        sx = random.randrange(cols)
        sy = random.randrange(rows)
        brightness = random.randint(50, 160)
        pygame.draw.circle(
            scene,
            (brightness, brightness - 20, brightness - 30),
            (sx, sy), 1
        )

    # Sun and layered glow
    sun_x = int(cols * 0.78)
    sun_y = int(rows * 0.29)
    radius = int(rows * 0.14)

    for r in range(5, 0, -1):
        pygame.draw.circle(
            scene,
            (65 + r * 12, 32 + r * 7, 24),
            (sun_x, sun_y),
            int(radius * (1 + r * 0.23))
        )

    # Animated rays
    for angle in range(0, 360, 8):
        a = math.radians(angle)
        inner = radius * 1.15
        outer = radius * (1.45 + math.sin(t * 2 + angle) * 0.05)
        x1 = sun_x + math.cos(a) * inner
        y1 = sun_y + math.sin(a) * inner
        x2 = sun_x + math.cos(a) * outer
        y2 = sun_y + math.sin(a) * outer
        pygame.draw.line(
            scene, (230, 145, 65),
            (int(x1), int(y1)), (int(x2), int(y2)), 1
        )

    pygame.draw.circle(scene, (175, 85, 40), (sun_x, sun_y), radius)
    pygame.draw.circle(scene, (235, 145, 60), (sun_x, sun_y), int(radius * 0.85))
    pygame.draw.circle(scene, (255, 190, 95), (sun_x, sun_y), int(radius * 0.65))
    pygame.draw.circle(scene, (255, 225, 155), (sun_x, sun_y), int(radius * 0.40))

    # Sun surface texture
    for i in range(18):
        angle = i * 2.4
        rr = random.randint(2, max(3, radius - 3))
        tx = sun_x + math.cos(angle) * rr
        ty = sun_y + math.sin(angle) * rr
        pygame.draw.circle(
            scene, (255, 200, 120), (int(tx), int(ty)), 1
        )

    # Clouds
    for i in range(5):
        cx = int((cols * (0.08 + i * 0.22) + t * 1.5) % cols)
        cy = int(rows * (0.48 + i * 0.055))
        for j in range(7):
            pygame.draw.circle(
                scene, (65, 38, 40),
                (cx + j * 3, cy + int(math.sin(j) * 2)), 3
            )

    # Flight, followed by the fall
    progress = min(t / 22, 1.0)

    if progress < 0.64:
        p = progress / 0.64
        ix = cols * (0.14 + p * 0.50)
        iy = rows * (0.76 - p * 0.40)
        draw_icarus(
            scene, ix, iy, max(18, int(cols * 0.13)), t
        )
    else:
        fall = min((progress - 0.64) / 0.36, 1.0)
        start_x = cols * 0.64
        start_y = rows * 0.36
        ix = start_x + fall * cols * 0.13
        iy = start_y + fall * rows * 0.63

        draw_icarus(
            scene, ix, iy, max(18, int(cols * 0.13)),
            t, falling=True
        )
        draw_falling_feathers(scene, ix, iy, fall * 5, cols, rows)

    pygame.draw.line(
        scene, (125, 60, 40),
        (0, int(rows * 0.89)),
        (cols, int(rows * 0.89)), 1
    )

    return scene


def convert_ascii(frame):
    rgb = pygame.surfarray.array3d(frame).transpose(1, 0, 2)

    lum = (
        rgb[:, :, 0] * 0.299 +
        rgb[:, :, 1] * 0.587 +
        rgb[:, :, 2] * 0.114
    )

    idx = np.clip(
        (lum / 255 * (len(RAMP) - 1)).astype(int),
        0, len(RAMP) - 1
    )

    return idx, rgb


def main():
    global screen

    running = True
    paused = False
    elapsed = 0.0
    last = time.time()
    speed = 1.0

    while running:
        now = time.time()
        dt = min(now - last, 0.1)
        last = now

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False

            elif e.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode(e.size, pygame.RESIZABLE)

            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_SPACE:
                    paused = not paused
                elif e.key == pygame.K_UP:
                    speed = min(speed + 0.2, 3.0)
                elif e.key == pygame.K_DOWN:
                    speed = max(speed - 0.2, 0.2)
                elif e.key == pygame.K_r:
                    elapsed = 0
                elif e.key == pygame.K_s:
                    pygame.image.save(screen, "icarus_ascii.png")

        if not paused:
            elapsed += dt * speed

        w, h = screen.get_size()
        cols = max(30, w // CW)
        rows = max(20, h // CH)

        frame = build_scene(cols, rows, elapsed)
        idx, rgb = convert_ascii(frame)

        screen.fill(BLACK)

        for y, x in zip(*np.nonzero(idx)):
            char = RAMP[idx[y, x]]
            if char == " ":
                continue

            c = tuple(int(v // 8 * 8) for v in rgb[y, x])
            key = (char, c)

            glyph = cache.get(key)
            if glyph is None:
                glyph = font.render(char, True, c)
                cache[key] = glyph

            screen.blit(glyph, (x * CW, y * CH))

        # ======================================
        # ENDING: FADE TO BLACK + FINAL QUOTE
        # ======================================
        # Icarus completes his fall at 22 seconds.
        # Fade the scene out, then reveal the final line.
        if elapsed >= 22.0:
            fade = min((elapsed - 22.0) / 3.0, 1.0)

            fade_layer = pygame.Surface((w, h))
            fade_layer.fill((0, 0, 0))
            fade_layer.set_alpha(int(255 * fade))
            screen.blit(fade_layer, (0, 0))

            # Bring the quote in after the scene has started fading.
            quote_progress = min(max((elapsed - 23.0) / 2.0, 0.0), 1.0)
            if quote_progress > 0:
                quote_font = pygame.font.SysFont("serif", max(20, min(34, w // 32)))
                quote = "He flew beyond the limits of man."
                quote_surface = quote_font.render(
                    quote, True, (235, 205, 160)
                )
                quote_surface.set_alpha(int(255 * quote_progress))

                quote_rect = quote_surface.get_rect(
                    center=(w // 2, h // 2)
                )
                screen.blit(quote_surface, quote_rect)

        pygame.display.set_caption(
            f"ICARUS // {clock.get_fps():.0f} FPS // SPEED {speed:.1f}x"
        )

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
