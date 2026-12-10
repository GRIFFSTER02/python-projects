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
    sway = math.sin(t*1.2)*1.3
    # Legs, sculpted thighs and calves
    pygame.draw.polygon(surf, (75, 60, 54), [(x-8*s,y+17*s),(x-22*s,y+22*s),(x-29*s,y+39*s),(x-25*s,y+43*s),(x-15*s,y+31*s),(x-3*s,y+29*s)])
    pygame.draw.polygon(surf, (150,119,91), [(x-8*s,y+17*s),(x-18*s,y+22*s),(x-24*s,y+37*s),(x-19*s,y+39*s),(x-10*s,y+28*s),(x-2*s,y+27*s)])
    pygame.draw.polygon(surf, (75,60,54), [(x+5*s,y+17*s),(x+18*s,y+22*s),(x+25*s,y+38*s),(x+22*s,y+43*s),(x+12*s,y+32*s),(x+1*s,y+29*s)])
    pygame.draw.polygon(surf, (150,119,91), [(x+5*s,y+17*s),(x+15*s,y+22*s),(x+20*s,y+36*s),(x+16*s,y+38*s),(x+8*s,y+28*s),(x,y+27*s)])
    pygame.draw.ellipse(surf, (91,70,58), (int(x-31*s),int(y+37*s),int(17*s),max(2,int(7*s))))
    pygame.draw.ellipse(surf, (91,70,58), (int(x+13*s),int(y+37*s),int(18*s),max(2,int(7*s))))

    # Torso silhouette and highlights
    pygame.draw.polygon(surf, (93,72,62), [(x-10*s,y-22*s),(x+10*s,y-22*s),(x+16*s,y-5*s),(x+12*s,y+18*s),(x+5*s,y+25*s),(x-7*s,y+24*s),(x-15*s,y+12*s),(x-16*s,y-5*s)])
    pygame.draw.polygon(surf, (150,119,91), [(x-9*s,y-20*s),(x+8*s,y-20*s),(x+12*s,y-4*s),(x+8*s,y+15*s),(x+2*s,y+20*s),(x-6*s,y+17*s),(x-12*s,y+8*s),(x-13*s,y-5*s)])
    pygame.draw.line(surf, (205,168,126), (int(x-10*s),int(y-13*s)), (int(x-1*s),int(y-8*s)), max(1,int(2*s)))
    pygame.draw.line(surf, (205,168,126), (int(x+10*s),int(y-13*s)), (int(x+1*s),int(y-8*s)), max(1,int(2*s)))
    pygame.draw.line(surf, (75,60,54), (int(x),int(y-7*s)), (int(x),int(y+15*s)), max(1,int(s)))
    for yy in (-1,5,11):
        pygame.draw.line(surf,(112,86,70),(int(x-7*s),int(y+yy*s)),(int(x-1*s),int(y+(yy+1)*s)),max(1,int(s)))
        pygame.draw.line(surf,(112,86,70),(int(x+1*s),int(y+(yy+1)*s)),(int(x+7*s),int(y+yy*s)),max(1,int(s)))

    # Raised arms and shoulders holding the sphere
    pygame.draw.polygon(surf,(105,79,65),[(x-12*s,y-19*s),(x-22*s,y-24*s),(x-30*s,y-40*s),(x-25*s,y-44*s),(x-14*s,y-31*s),(x-5*s,y-23*s)])
    pygame.draw.polygon(surf,(150,119,91),[(x-12*s,y-19*s),(x-20*s,y-25*s),(x-27*s,y-39*s),(x-23*s,y-41*s),(x-16*s,y-29*s),(x-7*s,y-22*s)])
    pygame.draw.polygon(surf,(105,79,65),[(x+12*s,y-19*s),(x+22*s,y-24*s),(x+30*s,y-40*s),(x+25*s,y-44*s),(x+14*s,y-31*s),(x+5*s,y-23*s)])
    pygame.draw.polygon(surf,(150,119,91),[(x+12*s,y-19*s),(x+20*s,y-25*s),(x+27*s,y-39*s),(x+23*s,y-41*s),(x+16*s,y-29*s),(x+7*s,y-22*s)])
    pygame.draw.line(surf,(150,119,91),(int(x-25*s),int(y-41*s)),(int(x-31*s),int(y-55*s)),max(2,int(6*s)))
    pygame.draw.line(surf,(150,119,91),(int(x+25*s),int(y-41*s)),(int(x+31*s),int(y-55*s)),max(2,int(6*s)))
    pygame.draw.circle(surf,(255,222,160),(int(x-31*s),int(y-55*s)),max(2,int(4*s)))
    pygame.draw.circle(surf,(255,222,160),(int(x+31*s),int(y-55*s)),max(2,int(4*s)))

    # Neck, head, hair and beard
    pygame.draw.rect(surf,(116,87,68),(int(x-4*s),int(y-29*s),max(2,int(8*s)),max(2,int(10*s))))
    pygame.draw.circle(surf,(188,145,106),(int(x+sway),int(y-34*s)),max(3,int(7*s)))
    pygame.draw.polygon(surf,(64,48,43),[(x-7*s,y-37*s),(x-5*s,y-43*s),(x+4*s,y-43*s),(x+8*s,y-36*s),(x+5*s,y-31*s),(x-5*s,y-31*s)])
    pygame.draw.polygon(surf,(125,91,68),[(x-4*s,y-31*s),(x+5*s,y-31*s),(x+3*s,y-23*s),(x,y-20*s),(x-3*s,y-24*s)])

    # Draped cloth sash
    pygame.draw.polygon(surf,(129,83,58),[(x-9*s,y+14*s),(x+9*s,y+14*s),(x+18*s,y+31*s),(x+8*s,y+27*s),(x+2*s,y+34*s),(x-4*s,y+24*s),(x-15*s,y+30*s)])
    pygame.draw.line(surf,(210,159,105),(int(x-7*s),int(y+17*s)),(int(x+10*s),int(y+29*s)),max(1,int(s)))
    pygame.draw.line(surf,(255,222,160),(int(x-20*s),int(y-25*s)),(int(x-26*s),int(y-39*s)),max(1,int(s)))
    pygame.draw.line(surf,(255,222,160),(int(x+20*s),int(y-25*s)),(int(x+26*s),int(y-39*s)),max(1,int(s)))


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
    radius = int(rows*.205)
    draw_sphere(scene,cols//2,int(rows*.235),radius)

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

    scale = max(.48,min(1.05,rows/65))
    draw_atlas(scene,cols*.5,rows*.69,scale,t)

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
