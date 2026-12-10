import pygame
import numpy as np
import math
import time
import random

# ==========================================
# ICARUS ASCII RENDERER
# ==========================================

pygame.init()

WIN = (1280, 720)
screen = pygame.display.set_mode(WIN, pygame.RESIZABLE)
pygame.display.set_caption("ICARUS // THE FALL OF THE SUN")

clock = pygame.time.Clock()

RAMP = " .'`^,:;Il!i~+_-?][}{1)(|\\/*tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

FONT_SIZE = 13
font = pygame.font.SysFont(
    "dejavusansmono,liberationmono,couriernew,monospace",
    FONT_SIZE,
    bold=True
)

CW, CH = font.size("M")
cache = {}


# ==========================================
# DRAWING HELPERS
# ==========================================

def polygon(surface, points, color):
    points = [(int(x), int(y)) for x, y in points]
    pygame.draw.polygon(surface, color, points)


def circle(surface, x, y, radius, color):
    pygame.draw.circle(
        surface,
        color,
        (int(x), int(y)),
        max(1, int(radius))
    )


# ==========================================
# DRAW ICARUS
# ==========================================

def draw_icarus(surface, x, y, scale, frame):
    gold = (255, 215, 160)
    wing = (235, 190, 135)
    dark = (100, 65, 55)

    flap = math.sin(frame * 4) * 3

    left_wing = [
        (x, y),
        (x - 5 * scale, y - 9 * scale + flap),
        (x - 13 * scale, y - 16 * scale + flap),
        (x - 10 * scale, y - 9 * scale),
        (x - 15 * scale, y - 12 * scale),
        (x - 10 * scale, y - 5 * scale),
        (x - 7 * scale, y),
    ]

    right_wing = [
        (x, y),
        (x + 5 * scale, y - 9 * scale - flap),
        (x + 13 * scale, y - 16 * scale - flap),
        (x + 10 * scale, y - 9 * scale),
        (x + 15 * scale, y - 12 * scale),
        (x + 10 * scale, y - 5 * scale),
        (x + 7 * scale, y),
    ]

    polygon(surface, left_wing, wing)
    polygon(surface, right_wing, wing)

    polygon(surface, [
        (x - 2 * scale, y),
        (x + 2 * scale, y),
        (x + 3 * scale, y + 9 * scale),
        (x, y + 12 * scale),
        (x - 3 * scale, y + 9 * scale),
    ], gold)

    circle(surface, x, y - 3 * scale, 2 * scale, gold)

    pygame.draw.line(
        surface, dark,
        (int(x), int(y + 10 * scale)),
        (int(x - 3 * scale), int(y + 15 * scale)),
        1
    )
    pygame.draw.line(
        surface, dark,
        (int(x), int(y + 10 * scale)),
        (int(x + 3 * scale), int(y + 15 * scale)),
        1
    )


# ==========================================
# BUILD SCENE
# ==========================================

def build_scene(cols, rows, t):
    scene = pygame.Surface((cols, rows))

    X, Y = np.meshgrid(
        np.linspace(0, 1, cols),
        np.linspace(0, 1, rows)
    )

    glow = np.exp(
        -((X - 0.79) ** 2 + (Y - 0.29) ** 2) * 9
    )

    sky = np.zeros((rows, cols, 3), dtype=np.uint8)
    sky[:, :, 0] = np.clip(13 + Y * 35 + glow * 75, 0, 255)
    sky[:, :, 1] = np.clip(12 + Y * 13 + glow * 28, 0, 255)
    sky[:, :, 2] = np.clip(30 + Y * 15 + glow * 8, 0, 255)

    pygame.surfarray.blit_array(scene, sky.transpose(1, 0, 2))

    # Stars
    random.seed(12)
    for _ in range(90):
        sx = random.randrange(cols)
        sy = random.randrange(rows)
        if random.random() > 0.35:
            circle(scene, sx, sy, 1, (130, 120, 115))

    # SUN
    sun_x = int(cols * 0.79)
    sun_y = int(rows * 0.30)
    sun_r = max(3, int(rows * 0.13))

    for angle in range(0, 360, 12):
        a = math.radians(angle)
        x1 = sun_x + math.cos(a) * sun_r * 1.15
        y1 = sun_y + math.sin(a) * sun_r * 1.15
        x2 = sun_x + math.cos(a) * sun_r * 1.65
        y2 = sun_y + math.sin(a) * sun_r * 1.65
        pygame.draw.line(
            scene, (230, 150, 65),
            (int(x1), int(y1)),
            (int(x2), int(y2)), 1
        )

    circle(scene, sun_x, sun_y, sun_r * 1.35, (105, 54, 35))
    circle(scene, sun_x, sun_y, sun_r * 1.15, (190, 100, 45))
    circle(scene, sun_x, sun_y, sun_r, (255, 170, 65))
    circle(scene, sun_x, sun_y, sun_r * 0.78, (255, 215, 120))
    circle(scene, sun_x, sun_y, sun_r * 0.55, (255, 240, 185))

    # Clouds
    for i in range(4):
        cx = int((cols * (0.12 + i * 0.23) + t * 3) % cols)
        cy = int(rows * (0.48 + i * 0.055))
        for j in range(5):
            circle(
                scene,
                cx + j * 3,
                cy + math.sin(j) * 2,
                3,
                (65, 43, 42)
            )

    # ICARUS FLYING TOWARDS THE SUN
    progress = (t * 0.055) % 1.0
    ix = int(cols * (0.13 + progress * 0.48))
    iy = int(rows * (0.76 - progress * 0.43))
    scale = max(0.65, rows / 65)

    draw_icarus(scene, ix, iy, scale, t)

    pygame.draw.line(
        scene,
        (100, 48, 37),
        (0, int(rows * 0.88)),
        (cols, int(rows * 0.88))
    )

    return scene


# ==========================================
# ASCII CONVERSION
# ==========================================

def convert_ascii(frame):
    rgb = pygame.surfarray.array3d(frame).transpose(1, 0, 2)

    lum = (
        rgb[:, :, 0] * 0.299
        + rgb[:, :, 1] * 0.587
        + rgb[:, :, 2] * 0.114
    )

    idx = np.clip(
        (lum / 255 * (len(RAMP) - 1)).astype(int),
        0,
        len(RAMP) - 1
    )

    return idx, rgb


# ==========================================
# MAIN WINDOW
# ==========================================

def main():
    global screen, font, CW, CH

    running = True
    paused = False
    start = time.time()
    frozen_time = 0.0
    speed = 1.0

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode(
                    event.size, pygame.RESIZABLE
                )

            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False

                elif event.key == pygame.K_SPACE:
                    if not paused:
                        frozen_time = (time.time() - start) * speed
                        paused = True
                    else:
                        start = time.time() - frozen_time / speed
                        paused = False

                elif event.key == pygame.K_UP:
                    speed = min(speed + 0.1, 3.0)
                    if not paused:
                        frozen_time = (time.time() - start) * speed

                elif event.key == pygame.K_DOWN:
                    speed = max(speed - 0.1, 0.1)
                    if not paused:
                        frozen_time = (time.time() - start) * speed

                elif event.key == pygame.K_s:
                    pygame.image.save(screen, "icarus_ascii.png")
                    print("Saved icarus_ascii.png")

        if not paused:
            t = (time.time() - start) * speed
        else:
            t = frozen_time

        w, h = screen.get_size()
        cols = max(30, w // CW)
        rows = max(20, h // CH)

        frame = build_scene(cols, rows, t)
        idx, rgb = convert_ascii(frame)

        screen.fill((0, 0, 0))

        # Draw coloured ASCII glyphs
        for y in range(rows):
            for x in range(cols):
                char = RAMP[idx[y, x]]

                if char == " ":
                    continue

                color = tuple(
                    int(v // 16 * 16) for v in rgb[y, x]
                )

                key = (char, color)
                glyph = cache.get(key)

                if glyph is None:
                    glyph = font.render(char, True, color)
                    cache[key] = glyph

                screen.blit(glyph, (x * CW, y * CH))

        status = "PAUSED" if paused else "FLYING"
        pygame.display.set_caption(
            f"ICARUS // {status} // "
            f"{clock.get_fps():.0f} FPS // SPEED {speed:.1f}x"
        )

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
