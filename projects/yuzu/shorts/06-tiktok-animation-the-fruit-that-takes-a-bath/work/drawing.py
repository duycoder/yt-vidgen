from math import ceil, cos, hypot, pi, sin

from PIL import Image, ImageDraw


RESAMPLE = Image.Resampling
INK = '#493124'
GOLD = '#ffcd4c'
CREAM = '#fff7df'
TEAL = '#205753'
ORANGE = '#f49f42'


class Canvas:
    def __init__(self, size=(540, 960), scale=2, color=None, image=None):
        self.s = scale
        self.im = image if image is not None else Image.new('RGBA', tuple(x * scale for x in size), color)
        self.d = ImageDraw.Draw(self.im)

    def coords(self, values):
        return tuple(round(v * self.s) for v in values)

    def oval(self, box, fill=None, outline=None, width=1):
        self.d.ellipse(self.coords(box), fill=fill, outline=outline, width=max(1, round(width * self.s)))

    def rect(self, box, fill, radius=0, outline=None, width=1):
        box = self.coords(box)
        width = max(1, round(width * self.s))
        if radius:
            self.d.rounded_rectangle(box, round(radius * self.s), fill, outline, width)
        else:
            self.d.rectangle(box, fill, outline, width)

    def line(self, points, fill, width=1, caps=True):
        points = [self.coords(p) for p in points]
        w = max(1, round(width * self.s))
        self.d.line(points, fill=fill, width=w, joint='curve')
        if caps:
            r = (w - 1) / 2
            for x, y in (points[0], points[-1]):
                self.d.ellipse((x-r, y-r, x+r, y+r), fill)

    def poly(self, points, fill=None, outline=None, width=1):
        if fill:
            self.d.polygon([self.coords(p) for p in points], fill=fill)
        if outline:
            self.line([*points, points[0]], outline, width)

    def path(self, start, segments, fill=None, outline=None, width=1, close=False):
        points = [start]
        for segment in segments:
            if len(segment) == 2:
                points.append(segment)
                continue
            x, y = points[-1]
            a, b, c, d, e, f = segment
            length = hypot(a-x, b-y) + hypot(c-a, d-b) + hypot(e-c, f-d)
            steps = max(6, ceil(length / 4))
            for i in range(1, steps+1):
                t = i / steps
                u = 1-t
                points.append((u**3*x + 3*u*u*t*a + 3*u*t*t*c + t**3*e,
                               u**3*y + 3*u*u*t*b + 3*u*t*t*d + t**3*f))
        if close or fill:
            self.poly(points, fill, outline, width)
        elif outline:
            self.line(points, outline, width)

    def arc(self, box, start, stop, outline, width):
        self.d.arc(self.coords(box), start, stop, outline, max(1, round(width * self.s)))

    def star(self, x, y, radius, fill, ratio=.29):
        self.poly([(x+cos(i*pi/4)*radius*(ratio if i%2 else 1),
                    y+sin(i*pi/4)*radius*(ratio if i%2 else 1)) for i in range(8)], fill)

    def paste(self, image, x=0, y=0):
        self.im.alpha_composite(image, self.coords((x,y)))


def clamp(t):
    return max(0., min(1., t))


def ease(t):
    t = clamp(t)
    return t*t*(3-2*t)


def mix(a, b, t):
    return a + (b-a)*t
