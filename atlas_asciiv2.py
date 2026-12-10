import pygame
import numpy as np
import math
import random
import time

pygame.init()
screen = pygame.display.set_mode((1280, 800), pygame.RESIZABLE)
pygame.display.set_caption("ATLAS // THE WEIGHT OF THE HEAVENS")
clock = pygame.time.Clock()

FONT_SIZE = 12
RAMP = " .'`^,:;Il!i~+_-?][}{1)(|\\/*tfjrxnuvczXYUJCLQ0OZmwqpdbkhao#MW&8%B@$"
font = pygame.font.SysFont("dejavusansmono,liberationmono,couriernew,monospace", FONT_SIZE, bold=True)
CW, CH = font.size("M")
cache = {}
brightness = 1.0


def draw_sphere(surf, cx, cy, r):
    # Atmospheric halo and blue stone globe
    for k in range(5, 0, -1):
        pygame.draw.circle(surf, (18+k*8, 29+k*9, 48+k*12), (cx, cy), int(r*(1+k*.13)))
    pygame.draw.circle(surf, (35, 55, 82), (cx, cy), r)
    pygame.draw.circle(surf, (53, 83, 115), (cx, cy), int(r*.91))
    pygame.draw.circle(surf, (76, 105, 133), (cx, cy), int(r*.76))

    # Longitude and latitude details
    for f in (-.72, -.38, 0, .38, .72):
        half = r * math.sqrt(max(0, 1-f*f))
        xx = cx + int(r*f)
        pygame.draw.ellipse(surf, (119, 145, 164),
                            (int(xx-half*.18), int(cy-half), max(2, int(half*.36)), int(half*2)), 1)
    for f in (-.62, -.28, .28, .62):
        yy = cy + int(r*f)
        half = r * math.sqrt(1-f*f)
        rect = pygame.Rect(int(cx-half), int(yy-r*.18), int(half*2), max(2, int(r*.36)))
        pygame.draw.arc(surf, (130, 151, 166), rect, 0, math.pi, 1)
        pygame.draw.arc(surf, (130, 151, 166), rect, math.pi, 2*math.pi, 1)

    continents = [
        [(-.55,-.15),(-.34,-.38),(-.13,-.30),(-.20,-.08),(-.42,.02)],
        [(.12,.10),(.35,-.02),(.54,.16),(.39,.40),(.18,.31)],
        [(-.08,.52),(.10,.42),(.23,.59),(.02,.70)]
    ]
    for shape in continents:
        pts = [(int(cx+a*r), int(cy+b*r)) for a,b in shape]
        pygame.draw.polygon(surf, (91, 119, 108), pts)
        pygame.draw.lines(surf, (139, 157, 139), True, pts, 1)
    pygame.draw.arc(surf, (190, 202, 205), (cx-r, cy-r, 2*r, 2*r), 3.58, 5.50, 2)


def draw_atlas(surf, x, y, s, t):
    """More monumental Atlas: planted stance, raised arms, hands under the globe."""
    x, y = int(x), int(y)
    sway = math.sin(t * 1.1) * 1.2

    shadow = (58, 48, 45)
    mid = (143, 108, 82)
    lit = (199, 157, 117)
    highlight = (239, 202, 151)
    deep = (83, 63, 55)
    cloth = (112, 68, 55)

    def P(points):
        return [(int(x + px*s), int(y + py*s)) for px, py in points]

    def L(a, b, colour, width=1):
        pygame.draw.line(surf, colour, P([a])[0], P([b])[0], max(1, int(width*s)))

    def E(rect, colour, width=0):
        xx, yy, ww, hh = rect
        pygame.draw.ellipse(
            surf, colour,
            (int(x+xx*s), int(y+yy*s), max(1,int(ww*s)), max(1,int(hh*s))),
            max(0,int(width*s))
        )

    # Rear cloth, trailing in the wind
    pygame.draw.polygon(surf, deep, P([
        (-10, 7), (-19, 17), (-28, 39), (-16, 34),
        (-5, 24), (7, 28), (21, 39), (16, 17), (10, 8)
    ]))
    pygame.draw.polygon(surf, cloth, P([
        (-10, 8), (-17, 19), (-22, 34), (-12, 29),
        (-3, 20), (8, 25), (17, 34), (13, 17), (8, 9)
    ]))
    L((-13, 14), (-20, 31), (184, 125, 86), 1)
    L((10, 15), (16, 31), (184, 125, 86), 1)

    # Legs: strong, braced stance
    pygame.draw.polygon(surf, shadow, P([
        (-10, 11), (-2, 13), (-5, 31), (-15, 43),
        (-25, 43), (-26, 39), (-18, 35), (-13, 22)
    ]))
    pygame.draw.polygon(surf, mid, P([
        (-9, 14), (-3, 16), (-8, 30), (-17, 40),
        (-23, 40), (-17, 34), (-12, 23)
    ]))
    pygame.draw.polygon(surf, shadow, P([
        (3, 13), (11, 11), (17, 25), (25, 38),
        (29, 42), (25, 45), (16, 42), (8, 31)
    ]))
    pygame.draw.polygon(surf, mid, P([
        (5, 15), (10, 14), (15, 27), (23, 39),
        (26, 41), (20, 40), (12, 30)
    ]))
    # Knees and calf contours
    E((-22, 31, 12, 10), lit)
    E((12, 29, 12, 11), lit)
    L((-17, 24), (-22, 36), highlight, 2)
    L((12, 24), (21, 38), highlight, 2)
    # Sandals and planted feet
    pygame.draw.polygon(surf, (67, 49, 43), P([
        (-27, 40), (-17, 39), (-12, 44), (-15, 47),
        (-30, 46), (-33, 44)
    ]))
    pygame.draw.polygon(surf, (67, 49, 43), P([
        (19, 40), (27, 40), (33, 44), (31, 47),
        (17, 46), (14, 43)
    ]))
    L((-27, 42), (-15, 43), (196, 145, 99), 1)
    L((19, 42), (31, 44), (196, 145, 99), 1)

    # Torso silhouette, broad shoulders and tapered waist
    pygame.draw.polygon(surf, deep, P([
        (-11,-24), (0,-28), (11,-24), (17,-14),
        (14,-1), (10,12), (5,18), (-7,18),
        (-13,9), (-17,-7), (-16,-18)
    ]))
    pygame.draw.polygon(surf, mid, P([
        (-10,-23), (0,-26), (10,-22), (14,-13),
        (11,-2), (8,10), (4,15), (-6,15),
        (-11,7), (-14,-7), (-13,-17)
    ]))
    # Pectorals, sternum and abdominal planes
    pygame.draw.polygon(surf, lit, P([(-13,-17),(-2,-20),(0,-13),(-5,-9),(-13,-11)]))
    pygame.draw.polygon(surf, lit, P([(13,-17),(2,-20),(0,-13),(5,-9),(13,-11)]))
    L((0,-13),(0,11),deep,1)
    L((-8,-7),(-1,-5),highlight,1)
    L((8,-7),(1,-5),highlight,1)
    for yy in (-1, 4, 9):
        L((-7,yy),(-1,yy+1),deep,1)
        L((7,yy),(1,yy+1),deep,1)
        L((-7,yy-1),(-3,yy),lit,1)
        L((7,yy-1),(3,yy),lit,1)

    # Raised shoulders and deltoids
    E((-20,-25,15,13), shadow)
    E((5,-25,15,13), shadow)
    E((-19,-24,12,10), lit)
    E((7,-24,12,10), lit)

    # Upper arms reaching high around the globe
    pygame.draw.polygon(surf, shadow, P([
        (-14,-22),(-22,-26),(-29,-39),(-26,-44),
        (-21,-41),(-13,-31),(-7,-25)
    ]))
    pygame.draw.polygon(surf, mid, P([
        (-15,-23),(-21,-27),(-27,-40),(-24,-41),
        (-19,-34),(-12,-28),(-8,-24)
    ]))
    pygame.draw.polygon(surf, shadow, P([
        (14,-22),(22,-26),(29,-39),(26,-44),
        (21,-41),(13,-31),(7,-25)
    ]))
    pygame.draw.polygon(surf, mid, P([
        (15,-23),(21,-27),(27,-40),(24,-41),
        (19,-34),(12,-28),(8,-24)
    ]))
    # Biceps/triceps highlights
    L((-20,-29),(-25,-39),highlight,2)
    L((-15,-27),(-20,-34),lit,2)
    L((20,-29),(25,-39),highlight,2)
    L((15,-27),(20,-34),lit,2)

    # Forearms angled inward, directly pressing against the globe
    L((-26,-41),(-29,-52),shadow,8)
    L((-26,-41),(-29,-52),mid,5)
    L((26,-41),(29,-52),shadow,8)
    L((26,-41),(29,-52),mid,5)
    L((-29,-46),(-30,-52),highlight,2)
    L((29,-46),(30,-52),highlight,2)

    # Hands and individual fingers curled over the globe's lower rim
    for side in (-1, 1):
        hx = side * 30
        pygame.draw.ellipse(
            surf, lit,
            (int(x+(hx-4)*s), int(y-56*s), max(2,int(9*s)), max(2,int(7*s)))
        )
        for finger in range(4):
            fx = hx + side * (finger * 1.4 - 2)
            L((fx, -55), (fx + side*1.3, -59 + finger*.7), highlight, 1.5)
        L((hx-side*2,-53),(hx+side*3,-51),deep,1)

    # Neck, face turned upward, hair and beard
    pygame.draw.rect(surf, mid, (int(x-4*s),int(y-31*s),max(2,int(8*s)),max(2,int(9*s))))
    pygame.draw.ellipse(surf, shadow, (int(x-8*s),int(y-45*s),int(16*s),int(17*s)))
    pygame.draw.ellipse(surf, lit, (int(x-6*s),int(y-43*s),int(12*s),int(14*s)))
    pygame.draw.polygon(surf, (54,43,40), P([
        (-8,-39),(-7,-46),(-2,-49),(6,-46),(9,-40),
        (5,-37),(-4,-37)
    ]))
    pygame.draw.polygon(surf, (111,77,59), P([
        (-5,-34),(5,-34),(4,-25),(1,-22),(-3,-25)
    ]))
    # Nose, brow and beard detail
    L((4,-39),(7,-37),deep,1)
    L((0,-40),(4,-40),deep,1)
    pygame.draw.polygon(surf, (83,57,48), P([
        (-5,-33),(5,-33),(4,-26),(0,-23),(-4,-27)
    ]))
    L((-3,-31),(0,-26),lit,1)

    # Laurel-like hair curls
    for i in range(5):
        E((-6+i*2,-47-(i%2),3,3), (105,75,52))

    # Draped waist cloth, folds and knot
    pygame.draw.polygon(surf, cloth, P([
        (-11,10),(10,10),(16,22),(9,19),(3,30),
        (-2,22),(-12,29),(-17,18)
    ]))
    pygame.draw.polygon(surf, (157,101,72), P([
        (-10,12),(8,12),(12,21),(5,18),(1,27),
        (-4,20),(-12,25),(-14,17)
    ]))
    L((-8,13),(3,23), (220,166,113),1)
    L((4,13),(8,19), (220,166,113),1)
    E((-2,10,5,5), (218,174,119))

    # Fine marble-like edge highlights
    L((-13,-18),(-17,-25),highlight,1)
    L((13,-18),(17,-25),highlight,1)
    L((-8,16),(-15,26),lit,1)
    L((7,15),(13,24),lit,1)


def build_scene(cols, rows, t):
    scene = pygame.Surface((cols, rows))
    X,Y = np.meshgrid(np.linspace(0,1,cols),np.linspace(0,1,rows))
    glow = np.exp(-((X-.5)**2+(Y-.2)**2)*5.5)
    horizon = Y**1.7
    pixels = np.zeros((rows,cols,3),dtype=np.uint8)
    pixels[:,:,0] = np.clip(7+horizon*26+glow*48,0,255)
    pixels[:,:,1] = np.clip(10+horizon*31+glow*63,0,255)
    pixels[:,:,2] = np.clip(24+horizon*48+glow*95,0,255)
    pygame.surfarray.blit_array(scene,pixels.transpose(1,0,2))

    random.seed(44)
    for i in range(150):
        sx,sy = random.randrange(cols),random.randrange(max(1,int(rows*.78)))
        twinkle = 85+int(55*(.5+.5*math.sin(t*1.8+i)))
        pygame.draw.circle(scene,(twinkle,twinkle,min(255,twinkle+25)),(sx,sy),1)

    # Distant drifting cloud bands
    for band in range(4):
        base_y = int(rows*(.30+band*.105))
        offset = int((t*(1.5+band*.35))%(cols+35))
        for j in range(9):
            cx = (j*(cols//7)+offset)%(cols+15)-8
            cy = base_y+int(math.sin(j*.8+t*.3)*2)
            pygame.draw.ellipse(scene,(25+band*4,37+band*4,57+band*5),(cx,cy,18,4))

    # The heavens: enormous celestial globe
    radius = int(rows*.235)
    draw_sphere(scene,cols//2,int(rows*.255),radius)

    # Broken stone plinth
    gy = int(rows*.91)
    pygame.draw.polygon(scene,(45,42,47),[
        (int(cols*.27),gy),(int(cols*.32),gy-5),(int(cols*.68),gy-5),
        (int(cols*.73),gy),(int(cols*.75),rows),(int(cols*.25),rows)])
    pygame.draw.line(scene,(125,105,89),(int(cols*.30),gy-5),(int(cols*.70),gy-5),2)
    for i in range(8):
        xx = int(cols*(.32+i*.045))
        line_end = (xx+random.randint(-5,5),rows)
        pygame.draw.line(scene,(82,72,69),(xx,gy-3),line_end,1)

    scale = max(.42,min(.72,rows/105))
    draw_atlas(scene,cols*.5,rows*.91,scale,t)

    # Floating dust
    for i in range(24):
        px = int((i*37+t*(2+i%3))%cols)
        py = int((i*19+t*1.7)%rows)
        if i%3 == 0:
            pygame.draw.circle(scene,(145,105,72),(px,py),1)
    return scene


def to_ascii(frame, level):
    rgb = pygame.surfarray.array3d(frame).transpose(1,0,2).astype(np.float32)
    rgb = np.clip(rgb*level,0,255).astype(np.uint8)
    lum = rgb[:,:,0]*.299+rgb[:,:,1]*.587+rgb[:,:,2]*.114
    idx = np.clip((lum/255*(len(RAMP)-1)).astype(np.int32),0,len(RAMP)-1)
    return idx,rgb


def main():
    global screen,brightness
    running,paused = True,False
    elapsed,previous = 0.0,time.time()

    while running:
        now = time.time()
        dt = min(now-previous,.08)
        previous = now

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                screen = pygame.display.set_mode(event.size,pygame.RESIZABLE)
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE,pygame.K_q):
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    elapsed,paused = 0.0,False
                elif event.key in (pygame.K_EQUALS,pygame.K_PLUS,pygame.K_KP_PLUS):
                    brightness = min(2.2,brightness+.1)
                elif event.key in (pygame.K_MINUS,pygame.K_KP_MINUS):
                    brightness = max(.25,brightness-.1)
                elif event.key == pygame.K_0:
                    brightness = 1.0

        if not paused:
            elapsed += dt

        w,h = screen.get_size()
        cols,rows = max(40,w//CW),max(25,h//CH)
        frame = build_scene(cols,rows,elapsed)
        idx,rgb = to_ascii(frame,brightness)
        screen.fill((5,7,15))

        ys,xs = np.nonzero(idx)
        for y,x in zip(ys,xs):
            char = RAMP[idx[y,x]]
            if char == " ":
                continue
            colour = tuple((rgb[y,x]//8*8).tolist())
            key = (char,colour)
            glyph = cache.get(key)
            if glyph is None:
                glyph = font.render(char,True,colour)
                cache[key] = glyph
            screen.blit(glyph,(x*CW,y*CH))

        state = "PAUSED" if paused else "HOLDING THE HEAVENS"
        pygame.display.set_caption(
            f"ATLAS // {state} // BRIGHTNESS {brightness:.1f} // SPACE pause | R reset | +/- brightness | 0 default"
        )
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()
