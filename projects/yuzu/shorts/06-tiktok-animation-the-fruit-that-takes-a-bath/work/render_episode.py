"""Render the episode from its original character sprites and final voice track."""

from array import array
from functools import lru_cache
from math import ceil, pi, sin
import json
from random import Random
import subprocess
import sys

from PIL import Image

from bath_art import end_background, font, room, tub_back, tub_front, words
from drawing import Canvas, CREAM, GOLD, INK, TEAL, RESAMPLE, clamp, ease, mix
from yuzu_art import CHARACTER, EPISODE, WORK, ARM_POSES, arm, eyes, fruit, layer


FPS = 30
WIDTH, HEIGHT = 1080, 1920
FFMPEG = WORK / 'ffmpeg.exe'
FFPROBE = WORK / 'ffprobe.exe'
VOICE = EPISODE / 'voice.m4a'
TIMINGS = json.loads((EPISODE / 'timings.json').read_text(encoding='utf-8'))
STARTS = [row['start'] for row in TIMINGS]
END_CARD = TIMINGS[-1]['end']
X_TEXT = 250

# Cue boundaries follow the supplied recording. Line breaks are intentional.
CUES = (
    (.28, .75, ('Whoa!',)),
    (.94, 2.11, ('Why am I in a bathtub?',)),
    (2.31, 2.87, ('Wait…',)),
    (3.03, 4.29, ('Why are there MORE', 'of me in here?')),
    (4.76, 6.62, ("It’s actually a", 'Japanese tradition!')),
    (6.86, 8.95, ('People float whole', 'yuzu fruits')),
    (8.95, 11.02, ('in hot baths around', 'the winter solstice.')),
    (11.54, 13.08, ('The custom is called', 'yuzu-yu!')),
    (13.25, 14.95, ('The warm water', 'fills the room')),
    (14.95, 16.22, ('with our lovely', 'citrus smell.')),
    (16.73, 18.03, ('So we’re not just', 'for eating!')),
    (18.25, 19.48, ('We’re bath buddies, too.',)),
    (19.67, 21.15, ('Want more', 'yuzu surprises?')),
    (21.37, END_CARD, ('Search The Boi Fruit', 'on YouTube!')),
)


def voice_levels():
    duration = float(subprocess.check_output([
        FFPROBE, '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'default=nw=1:nk=1', VOICE,
    ]))
    samples = array('h', subprocess.check_output([
        FFMPEG, '-v', 'error', '-i', VOICE, '-ar', '12000', '-ac', '1',
        '-f', 's16le', '-c:a', 'pcm_s16le', '-',
    ]))
    count = round((duration + 2.5) * FPS)
    levels = []
    window = 12000 // FPS
    for n in range(count):
        section = samples[n * window:(n + 1) * window]
        energy = sum(sample * sample for sample in section) / max(1, len(section))
        levels.append(energy ** .5 / 32768)
    return levels


def mouth_shape(levels, index):
    current = levels[index]
    if current < .009:
        return 'closed'
    smooth = (.66 * current + .34 * levels[max(0, index - 1)])
    if smooth < .039:
        return 'small'
    if smooth < .092:
        return 'round'
    return 'wide'


@lru_cache(maxsize=None)
def part(name):
    with Image.open(CHARACTER / f'{name}.png') as im:
        return im.convert('RGBA')


@lru_cache(maxsize=60)
def eye_art(expression, direction, blink):
    if blink or expression == 'relaxed':
        return part('eyes_closed')
    if expression == 'neutral' and direction == (0, 0):
        return part('eyes_open')
    # The original character drawing defines the alternate gaze and brows.
    c = Canvas((286, 286), 4)
    eyes(c, expression, direction)
    return c.im.resize((572, 572), RESAMPLE.LANCZOS)


def character(c, x, y, scale, angle, expression, direction, blink, mouth,
              arms=None, hands=('round', 'round'), feet=False, towel=False,
              waterline=None, stretch=1):
    sprite = Canvas((286, 286))
    if feet:
        sprite.paste(part('legs'))
    if arms is None:
        sprite.paste(part('arm_left'))
        sprite.paste(part('arm_right'))
    else:
        arm(sprite, -1, arms[0], hands[0])
        arm(sprite, 1, arms[1], hands[1])
    sprite.paste(part('body'))
    sprite.paste(eye_art(expression, direction, blink))
    sprite.paste(part('mouth_closed' if mouth == 'closed' else f'mouth_talking_{mouth}'))
    if towel:
        sprite.paste(layer('towel'))
    # Rotate around the original 572 px canvas center, then place the fruit at its body center.
    width = round(572 * scale / stretch ** .45)
    height = round(572 * scale * stretch)
    posed = sprite.im.resize((width, height), RESAMPLE.LANCZOS)
    if abs(angle) > .1:
        posed = posed.rotate(angle, RESAMPLE.BICUBIC, expand=True)
    left = x - posed.width / 4
    top = y - posed.height / 4 - 21 * scale * stretch
    if waterline is not None:
        visible = max(0, min(posed.height, round((waterline - top) * 2)))
        if visible == 0:
            return
        posed = posed.crop((0, 0, posed.width, visible))
    c.paste(posed, left, top)


def blink_at(t):
    return any(0 <= t - when < .115 for when in (2.39, 5.47, 8.23, 11.47, 14.21, 17.64, 20.45, 24.00))


def interpolate_arm(a, b, t):
    return tuple(mix(start, end, ease(t)) for start, end in zip(a, b))


def pulse(t, start, duration):
    return sin(pi * clamp((t - start) / duration)) ** 2


@lru_cache(maxsize=5)
def staged_room(shot):
    c = Canvas(image=room(shot).copy())
    c.paste(tub_back())
    return c.im


@lru_cache(maxsize=1)
def front_layer():
    im = tub_front()
    box = im.getbbox()
    return im.crop(box), box[0] / 2, box[1] / 2


@lru_cache(maxsize=135)
def floating_art(size, turn):
    c = Canvas((100, 100))
    fruit(c, 50, 50, size, turn)
    return c.im


def ripple(c, x, y, rx, color, opacity=1, complete=False):
    ry = rx * .17
    rgb = tuple(round(mix(base, target, opacity)) for base, target in zip((126, 183, 174), color))
    if complete:
        c.arc((x-rx, y-ry, x+rx, y+ry), 197, 333, rgb, 1.4)
    c.arc((x-rx, y-ry, x+rx, y+ry), 14, 165, rgb, 1.8)


def floating(c, x, y, size, turn, t, seed, lift=0):
    shift = sin(t * 3.4 + seed) * 2
    y += shift
    ripple(c, x, y + 15, (40 + 5*sin(t*3 + seed))*size, (234, 250, 221), .8, True)
    sprite = floating_art(size, round((turn + 4*sin(t*2.5 + seed)) / 3) * 3)
    c.paste(sprite, x - 50, y - 50 - lift)
    if lift < 8:
        c.path((x-21*size, y+16*size), [(x-9*size,y+20*size,x+7*size,y+22*size,x+23*size,y+17*size)],
               outline='#f0f7d7', width=1.7)


def curls(c, t, fragrant=False, end=False):
    points = ((102, 491, .73), (412, 481, .8), (370, 498, .52))
    if fragrant:
        points = ((114, 532, 1.0), (368, 534, 1.15), (424, 510, .66))
    if end:
        points = ((102, 459, .7), (410, 470, .8))
    overlay = Canvas()
    for i, (x, y, scale) in enumerate(points):
        phase = (t * .52 + i * .31) % 1
        dx = 8 * sin(phase * 2*pi + i)
        y -= phase * (74 if fragrant else 50)
        alpha = round((205 if fragrant else 138) * sin(pi * phase) ** .85)
        color = (254, 226, 131, alpha) if fragrant else (255, 251, 226, alpha)
        overlay.path((x+dx,y), [(x+20*scale+dx,y-9*scale,x-17*scale+dx,y-21*scale,x-3*scale+dx,y-33*scale),
                               (x+8*scale+dx,y-43*scale,x+20*scale+dx,y-47*scale,x+13*scale+dx,y-58*scale)],
                     outline=color, width=3.3 if fragrant else 2.8)
        if fragrant:
            overlay.star(x+dx+(19 if i%2 else -17), y-30*scale, 4+2*sin(phase*pi), (255, 241, 178, alpha))
    c.paste(overlay.im)


SNOW_RNG = Random(42)
SNOW = [(SNOW_RNG.uniform(126, 410), SNOW_RNG.uniform(0, 147),
         SNOW_RNG.uniform(1.1, 2.6), SNOW_RNG.uniform(11, 27)) for _ in range(28)]


def snow(c, t):
    for i, (x, y, r, speed) in enumerate(SNOW):
        x += sin(t * .7 + i * 2.5) * 6
        y = 223 + (y + t * speed) % 150
        if x - r < 270 < x + r + 7 or y - r < 322 < y + r + 6:
            continue
        c.oval((x-r, y-r, x+r, y+r), '#f6fbef')


def drops(c, t, index=0):
    if index == 0:
        origins = ((140,525,-61,-160),(150,526,-109,-178),(369,524,62,-184),
                   (349,525,114,-204),(353,519,41,-230),(130,520,-73,-119))
    else:
        origins = ((156,446,-48,-100),(161,448,-11,-122),(154,449,-79,-74))
    if not 0 <= t < .82:
        return
    for i, (x, y, vx, vy) in enumerate(origins):
        px = x + vx*t
        py = y + vy*t + 252*t*t
        if py < y + 8:
            r = (4.3 + (i % 3) * 1.5) * (1 - .45*t)
            c.oval((px-r, py-r*1.45, px+r, py+r*1.45), '#d8f5e6', '#55978e', 1.5)


@lru_cache(maxsize=14)
def title(shot):
    c = Canvas((500, 113))
    # A small offset edge gives each title the same readable paper-cut treatment.
    labels = {
        1: ('A FRUIT BATH?!', None, 51, 389),
        2: ('A JAPANESE', 'TRADITION', 43, 342),
        3: ('YUZU-YU', None, 60, 308),
        4: ('MORE YUZU', 'SURPRISES!', 45, 363),
    }
    first, second, size, width = labels[shot]
    left, right = X_TEXT - width / 2, X_TEXT + width / 2
    bottom = 101 if second else 81
    c.rect((left+3, 11, right+3, bottom+5), '#9b6948', radius=23)
    c.rect((left, 6, right, bottom), CREAM, radius=22, outline=INK, width=2.8)
    c.rect((left+5, 11, right-5, bottom-5), None, radius=18, outline='#ead6a0', width=1)
    if second:
        words(c, X_TEXT, 34, first, size, TEAL, True)
        words(c, X_TEXT, 72, second, size+2, '#984d30', True)
    else:
        words(c, X_TEXT, 42.5, first, size, TEAL, True)
    for x, y, radius in ((left-18, bottom-22, 8), (right+17, 19, 8)):
        c.star(x, y, radius + 1, '#764e32')
        c.star(x, y, radius - 1.4, GOLD)
    return c.im


@lru_cache(maxsize=24)
def caption(lines):
    c = Canvas((500, 100))
    size = 31
    if len(lines) == 1:
        positions = (58,)
    else:
        positions = (40, 75)
    for y, line in zip(positions, lines):
        while font(size).getlength(line) > 746:
            size -= 1
        words(c, X_TEXT, y+2, line, size, '#472b24', stroke='#472b24', width=4)
        words(c, X_TEXT, y, line, size, '#ffffff', stroke='#472b24', width=3)
    return c.im


def end_card(t):
    c = Canvas(image=end_background().copy())
    c.oval((149, 523, 360, 552), '#ead185')
    c.oval((179, 529, 333, 547), '#e3c379')
    curls(c, t, end=True)
    wave = sin(t * 11.3)
    arms = ((31, 184, 18, 190), (253, 150, 266 + 4*wave, 126 + 7*wave))
    character(c, 250, 414 + 2.8*sin(t*4.2), 1.16, wave*1.4, 'neutral', (0,0), blink_at(t+END_CARD),
              'closed', arms, ('round', 'wave'), True, True)
    c.paste(title(4), 0, 103)
    c.rect((54, 581, 449, 706), '#c89648', radius=24)
    c.rect((50, 575, 445, 699), TEAL, radius=24, outline=INK, width=3)
    c.rect((56, 581, 439, 693), None, radius=19, outline='#518079', width=1.2)
    words(c, 248, 608, 'Search The Boi Fruit on YouTube', 22, '#fff8e3')
    c.line(((92, 630),(404, 630)), '#518079', 1.1)
    words(c, 248, 659, '@TheBoiFruit', 50, '#ffdd77', True)
    return c.im


def bath_frame(shot, t, local, mouth):
    c = Canvas(image=staged_room(shot).copy())
    bob = sin(t * 4.3) * 2.5
    blink = blink_at(t)
    eyes_where = (0, 0)
    arms = None
    hands = ('round', 'round')
    stretch = 1
    contact = 0
    if shot == 1:
        jump = ease(local / .37)
        overshoot = 21 * pulse(local, .23, .51)
        x, y, scale = 252, 570 - 114*jump - overshoot + bob, 1.23
        stretch = 1 + .08*pulse(local, .13, .42) - .035*pulse(local,.58,.41)
        react = pulse(local, 2.83, .74)
        scale += .052 * react
        idle_angle = 1.8*sin(local*7.5)*(1 - .6*ease(local/3))
        angle = idle_angle - 3.5*pulse(local,.96,1.32) + 3*react
        expression = 'surprised' if local < .89 or local > 2.78 else 'neutral'
        eyes_where = ((-7, 8) if .92 < local < 2.10 else ((8, 5) if 2.10 <= local < 2.78 else (0, 3)))
        panic = (1 - ease((local - 2.0) / .55)) * ease(local / .22)
        flutter = sin(local*16)
        left = (26, 168, 17 + 5*flutter, 146 + 13*flutter)
        right = (253, 163, 274 - 4*flutter, 146 - 13*flutter)
        arms = tuple(interpolate_arm(rest, lifted, panic) for rest,lifted in zip(ARM_POSES['neutral'], (left,right)))
        left_fruit = 122
    elif shot == 2:
        contact = pulse(local, .15, 1.28)
        x, y, scale = 262 + 7*contact, 450 + 4*contact + bob, 1.18
        angle = -7*contact + 1.3*sin(t*3)
        expression = 'proud' if local > 1.05 else 'neutral'
        eyes_where = (-9, 5) if local < 1.10 else ((-5, 5) if 2.05 < local < 3.8 else (0, 0))
        point = ease((local-1.65)/.32) * (1-.68*ease((local-4.2)/.7))
        left = (29, 175, 15, 178 + 4*sin(local*6))
        arms = (interpolate_arm(ARM_POSES['neutral'][0], left, point), ARM_POSES['proud'][1])
        hands = ('point' if point > .55 else 'round', 'round')
        left_fruit = 113 + 38*contact + 3*sin(local*4)
    elif shot == 3:
        snow(c, local)
        inhale = pulse(local, 3.03, 1.50)
        x, y, scale, angle = 246, 457 + bob - 7*inhale, 1.15 + .025*inhale, -4 + 2*sin(local*2.6)
        expression = 'relaxed' if 3.37 < local < 4.78 else 'neutral'
        eyes_where = (5, -3) if 2.78 < local < 3.37 else (0, 0)
        arms = ((29, 181, 23, 188), (255, 174, 266, 180))
        left_fruit = 109
    else:
        spring = pulse(local, 1.45, .46)
        x, y, scale, angle = 255, 467 - 12*spring + 1.7*bob*.40, 1.13, 2*sin(local*2.3)
        expression = 'proud'
        thumbs = ease((local-1.45)/.24) * (1-ease((local-3.1)/.4))
        wave = ease((local-3.2)/.35)
        eyes_where = (-7,6) if 1.60 < local < 3.15 else (0,0)
        left = interpolate_arm(ARM_POSES['proud'][0], (31, 178, 17, 172), thumbs)
        right = interpolate_arm(ARM_POSES['proud'][1], (251, 153, 266+4*sin(local*11), 130+10*sin(local*11)),wave)
        arms = (left, right)
        hands = ('thumb' if thumbs > .4 else 'round', 'wave' if wave > .45 else 'round')
        left_fruit = 123

    for rx, ry, radius, seed in ((115, 555, 35, .1), (383, 562, 40, .3), (237, 533, 35, .5), (437, 545, 20, .7)):
        flow = (local * .61 + seed) % 1
        ripple(c, rx, ry, radius*mix(.58,1.4,flow), (224, 244, 219), sin(pi*flow)*.64)
    floating(c, 388, 531, .72, 10, t, 2)
    floating(c, 421, 554, .48, -10, t, 1)
    floating(c, 85, 541, .46, -20, t, 1.2)
    if shot != 4:
        character(c,x,y,scale,angle,expression,eyes_where,blink,mouth,arms,hands, waterline=554,stretch=stretch)
        if y < 540:
            c.path((x-61, 554), [(x-21,560,x+27,557,x+61,554)], outline='#d4eee0', width=2)
        floating(c, left_fruit, 519, .72, -9, t, 3, lift=24*contact)
        floating(c, 154 if shot == 3 else 161, 559, .65, 17, t, 2.5)
        floating(c, 342, 557, .60, -11, t, 3.5)
        c.paste(*front_layer())
    else:
        floating(c, left_fruit, 529, .73, -12, t, 3)
        floating(c, 371, 558, .59, -11, t, 3.5)
        c.paste(*front_layer())
        c.oval((176, 577, 334, 588), '#cb8d61')
        character(c,x,y,scale,angle,expression,eyes_where,blink,mouth,arms,hands,True,True)

    curls(c, local, fragrant=shot == 3 and local > 1.7)
    if shot == 1:
        drops(c, local-.12)
        if 2.79 < local < 3.57:
            scale = pulse(local,2.79,.78)
            for x,y,r in ((112,422,11),(391,400,11),(416,427,7)):
                c.star(x,y,r*scale,'#fff1ab')
    if shot == 2:
        if .64 < local < .94:
            for x, y, dx in ((131,474,-7),(141,465,-4)):
                c.line(((x,y),(x+dx,y-7)), '#a56c42', 2.3)
    c.paste(title(shot), 0, 96 if shot == 3 else 103)
    for start, stop, lines in CUES:
        if start <= t < stop:
            c.paste(caption(lines), 0, 601)
            break
    return c.im


def frame(index, levels):
    t = index / FPS
    if t >= END_CARD:
        card = end_card(t - END_CARD)
        progress = ease((t - END_CARD) / .19)
        if progress < 1:
            still = bath_frame(4, END_CARD, END_CARD-STARTS[-1], 'closed')
            return Image.blend(still, card, progress)
        return card
    shot = max((i for i, start in enumerate(STARTS, 1) if t >= start), default=0)
    if shot == 0:
        return bath_frame(1, t, 0, 'closed')
    return bath_frame(shot,t,t-STARTS[shot-1],mouth_shape(levels,index))


def render(levels):
    intermediate = WORK / 'episode-render.mp4'
    command = [FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
               '-f', 'rawvideo', '-pixel_format', 'rgba', '-video_size', f'{WIDTH}x{HEIGHT}',
               '-framerate', str(FPS), '-i', '-', '-i', VOICE,
               '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'libx264', '-preset', 'fast',
               '-crf', '17', '-threads', '8', '-pix_fmt', 'yuv420p',
               '-vf', 'scale=out_color_matrix=bt709', '-color_primaries', 'bt709',
               '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv',
               '-c:a', 'copy', '-movflags', '+faststart', intermediate]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for i in range(len(levels)):
            encoder.stdin.write(frame(i, levels).tobytes())
            if i % 120 == 0:
                print(f'{i}/{len(levels)} frames', flush=True)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError('FFmpeg could not encode the episode')
    intermediate.replace(EPISODE / 'short.mp4')


if __name__ == '__main__':
    levels = voice_levels()
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            index = ceil(float(arg) * FPS)
            frame(index, levels).convert('RGB').save(WORK / f'preview-{index:04}.png')
    else:
        render(levels)
