"""Animated section views for Concrete Boat."""
from math import sin, cos, pi
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

INK, WHITE, GOLD = '#102338', '#fff6df', '#ffbf50'
BLUE, WATER, STEEL, STONE = '#59e5fa', '#125e80', '#acbcc8', '#84959e'
TITLES = {4:'Compression', 5:'Steel bridges the crack', 9:'Pressure test',
          10:'Rebar chairs', 11:'Tie the crossings', 12:'Shotcrete',
          17:'Skimmer basket', 18:'Pump', 19:'Return jet'}


@lru_cache(None)
def font(size):
    return ImageFont.truetype('arialbd.ttf', size)


def draw_detail(image, scene, t):
    if scene not in TITLES:
        return
    panel = Image.new('RGBA', (650, 310))
    d = ImageDraw.Draw(panel)
    d.rounded_rectangle((0, 0, 649, 309), 26, INK, '#46617a', 2)

    def phase(start=0, end=1):
        p = min(1, max(0, (t-start)/(end-start)))
        return p*p*(3-2*p)

    def line(points, color=WHITE, width=4):
        d.line(points, color, width, joint='curve')

    def dot(x, y, r, color=BLUE):
        d.ellipse((x-r, y-r, x+r, y+r), color)

    def label(x, y, text, color=WHITE, size=24):
        d.text((x, y), text, color, font(size), anchor='mm')

    def rod(x, y, end):
        line([(x,y),(end,y)], '#546b7c', 23)
        line([(x,y-5),(end,y-5)], STEEL, 5)
        for a in range(int(x)+5, int(end)-6, 17):
            line([(a,y+9),(a+6,y-9)], WHITE, 3)

    def flow(left, right, y):
        for i in range(9):
            dot(left+(right-left)*((i/9+2*t)%1), y, 4)

    title = TITLES[scene]
    if scene in (4, 5):
        bend = phase(.4,.85) if scene == 4 else 1
        squeeze = 22*sin(pi*phase(0,.42)) if scene == 4 else 0
        if bend:
            title = 'Tension on the outside'
        if scene == 5:
            title = TITLES[5]
        xs = range(-200,201,5)
        def curve(x):
            return 150+58*bend*(1-(x/200)**2)
        d.polygon([(325+x*(1-squeeze/200),curve(x)+j)
                   for j in (-40,40) for x in (xs if j<0 else reversed(xs))], STONE)
        if not bend:
            for side in [-1,1]:
                x = 325+side*(210-squeeze)
                line([(325+side*285,150),(x,150)], GOLD, 9)
                line([(x+side*17,132),(x,150),(x+side*17,168)], GOLD, 8)
        else:
            line([(325+x,curve(x)+40) for x in xs], GOLD, 5)
            h = 60*(phase(.69,.94) if scene==4 else 1)
            line([(325+dx,248-h*i/4) for i,dx in enumerate([0,-9,4,-3,1])], INK, 8)
            if scene == 4:
                line([(325,70),(325,curve(0)-47)], GOLD, 7)
                d.polygon([(311,curve(0)-65),(339,curve(0)-65),(325,curve(0)-42)],GOLD)
            else:
                pts = [(325+x,curve(x)+17) for x in xs if x<=400*phase(0,.47)-200]
                if len(pts)>1:
                    line(pts, INK, 22)
                    line(pts, GOLD, 12)
    elif scene == 9:
        line([(99,223),(99,190),(325,190),(325,140)], STEEL, 24)
        line([(320,190),(551,190),(551,223)], STEEL, 24)
        for x in [99,551]:
            line([(x-23,225),(x+23,225)], GOLD, 15)
            label(x,264,'Cap')
        dot(325,131,74,STEEL)
        dot(325,131,66,INK)
        for i in range(17):
            a = pi*(.75+i*1.5/16)
            line([(325+r*cos(a),131+r*sin(a)) for r in [48,59]], GOLD if i==12 else WHITE, 4)
        a = pi*(.75+1.125*phase(0,.34))
        line([(325,131),(325+46*cos(a),131+46*sin(a))],GOLD,6)
        dot(325,131,9,GOLD)
        if t>.4:
            label(325,261,'Holding steady',GOLD)
    elif scene in (10,12):
        d.rectangle((44,244,606,273),'#6c5647')
        for x in [150,500]:
            y = 244-74*(phase(0,.26) if scene==10 else 1)
            line([(x-44,244),(x-15,y),(x+15,y),(x+44,244)], GOLD, 9)
        if scene==12:
            x = 46+556*phase(0,.88)
            d.polygon([(45,101),(max(45,x-75),101),(x,244),(45,244)], STONE)
            for i in range(95):
                p = (t*7+i*.317)%1
                dot(x-32+(i%15-7)*p*4,82+144*p,2+i%3,STEEL)
            line([(x+14,66),(x-32,97)],WHITE,22)
        y = 158 if scene==12 else 80+78*phase(.23,.62)
        rod(65,y,584)
        for x in (220,430):
            dot(x,y-27,17,INK)
            dot(x,y-27,13,STEEL)
        if scene==10 and t>.62:
            label(325,208,'Clearance',GOLD)
        if scene==12 and t>.67:
            label(220,208,'Filled below',INK)
    elif scene==11:
        for x in (106,221,336,451):
            line([(x,76),(x,273)],STEEL,15)
        for y in (108,174,240):
            rod(53,y,462)
        for i in range(12):
            x,y = 106+115*(i%4),108+66*(i//4)
            if t>i*.044:
                for sign in (1,-1):
                    line([(x-18,y+18*sign),(x+18,y-18*sign)],GOLD,5)
        pts = [(451,240),(512,240)]+[(512+54*sin(a*pi/32),186+54*cos(a*pi/32)) for a in range(17)]+[(566,y) for y in range(185,62,-5)]
        line(pts,STEEL,16)
        line(pts[:2+int((len(pts)-2)*phase(.5,.95))],GOLD,9)
        if t>.56:
            title='Continuous bend into wall'
    elif scene==17:
        d.rectangle((38,124,596,234), WATER)
        d.rectangle((385,230,464,294), WATER)
        line([(38,124),(596,124)],BLUE)
        line([(302,106),(302,63),(585,63),(585,234),(465,234)],STEEL,16)
        line([(302,163),(302,234),(384,234)],STEEL,16)
        for x in range(349,514,18):
            line([(x,146),(x,204)], WHITE,3)
        for y in range(147,206,14):
            line([(346,y),(515,y)],WHITE,3)
        x,y = 76+338*phase(0,.6),120+62*phase(.43,.71)
        d.polygon([(x-32,y+6),(x-10,y-14),(x+14,y-12),(x+32,y-6),(x+8,y+14),(x-12,y+13)],GOLD)
        line([(x-36,y+8),(x+17,y-4)],INK,3)
        for i in range(8):
            p=(i/8+t*1.3)%1
            dot(min(424,62+p*535),141+max(0,p-.68)*440,4,GOLD)
    elif scene==18:
        d.rectangle((38,148,611,194),WATER)
        flow(41,606,171)
        dot(178,171,87,STEEL)
        dot(178,171,77,WATER)
        for i in range(6):
            a = i*pi/3+t*12
            line([(178+r*cos(a+r*.012),171+r*sin(a+r*.012)) for r in range(14,70,3)],BLUE,10)
        dot(178,171,19,WHITE)
        d.rounded_rectangle((366,83,532,257),24,WATER,STEEL,7)
        line([(407+i*11,107+128*(i%2)) for i in range(9)],WHITE,7)
        label(450,36,'Filter',GOLD,28)
        for i in range(5):
            dot(min(402,266+250*phase(.24+i*.06,.71+i*.06)),149+i*10,5,GOLD)
        flow(497,595,172)
    elif scene==19:
        d.rectangle((197,101,609,273), WATER)
        line([(198,100),(609,100)],BLUE)
        line([(181,73),(181,274)],STONE,32)
        line([(42,186),(213,186)],STEEL,48)
        line([(42,186),(213,186)],WATER,30)
        flow(44,209,186)
        for i in range(34):
            p = (i*.213+2*t)%1
            dot(216+370*p,186+(i%9-4)*17*p,5-i%3,BLUE)
        if t>.36:
            label(457,36,'Sanitizer',GOLD,26)
            for i in range(19):
                p=(i*.113+phase(.36,1)*1.3)%1
                dot(446+130*p,62+180*p+(i%5-2)*20*p,4,GOLD)
    d.text((30,19),title,WHITE,font(28))
    image.paste(panel,(35,680),panel)


