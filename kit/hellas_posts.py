"""HV Hellas post-kit: maakt social-media-posts in de huisstijl met Pillow.
Uitknippen van spelers: U2-Net-p (Qin et al., Apache-2.0, model uit github.com/danielgatis/rembg), via OpenCV.

Gebruik (bijvoorbeeld in ChatGPT):
    import sys; sys.path.insert(0, '/mnt/data/hellas_kit')
    from hellas_posts import *
    img = matchday(foto='/mnt/data/foto.jpg', team='HS1', thuis='Hellas', uit='Houten',
                   datum='ZA 26 SEP', tijd='19:00', hal='Hellas Hal', competitie='Next Handball League')
    img.save('/mnt/data/matchday.png')

Alle functies geven een PIL.Image terug. Tekst altijd in het Nederlands. Formaten:
feed 1080x1350 (4:5), vierkant 1080x1080, story 1080x1920, linkbeeld 1200x628.
"""
import os, math

KIT_VERSIE = 'hellas-postkit 2026-11-11a'
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

HERE = os.path.dirname(os.path.abspath(__file__))
A = lambda n: os.path.join(HERE, 'assets', n)
F = lambda n: os.path.join(HERE, 'fonts', n)

# ------------------------------------------------------------------ huisstijl
HELLASBLAUW = (0, 89, 171)
NACHTBLAUW = (0, 45, 86)
ZAALLIJN = (184, 208, 232)
SIGNAALBLAUW = (32, 70, 255)
GOUD = (230, 174, 16)
WIT = (255, 255, 255)
INKT = (14, 14, 14)

_FONTS = {'kop': 'Saira-Cond800.ttf', 'label': 'Saira-Wide600.ttf', 'label2': 'Saira-Wide700.ttf',
          'naam': 'Saira-Name600.ttf', 'tekst': 'Kanit-Regular.ttf', 'tekst2': 'Kanit-Medium.ttf'}
_cache = {}


def font(rol, px):
    key = (rol, int(px))
    if key not in _cache:
        _cache[key] = ImageFont.truetype(F(_FONTS[rol]), int(px))
    return _cache[key]


# ------------------------------------------------------------------ helpers
def canvas(w, h, kleur=NACHTBLAUW):
    return Image.new('RGBA', (w, h), kleur + (255,))


def verloop(img, stops, richting='v'):
    """stops: [(pos 0..1, (r,g,b), alpha 0..255)], lineair verloop over de hele afbeelding"""
    w, h = img.size
    n = h if richting == 'v' else w
    strip = Image.new('RGBA', (1, n) if richting == 'v' else (n, 1))
    px = strip.load()
    for i in range(n):
        t = i / max(n - 1, 1)
        for (p0, c0, a0), (p1, c1, a1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                f = (t - p0) / max(p1 - p0, 1e-6)
                c = tuple(int(c0[k] + (c1[k] - c0[k]) * f) for k in range(3)) + (int(a0 + (a1 - a0) * f),)
                break
        else:
            c = stops[-1][1] + (stops[-1][2],)
        px[(0, i) if richting == 'v' else (i, 0)] = c
    img.alpha_composite(strip.resize((w, h)))
    return img


def foto_vullend(pad, w, h, focus=(0.5, 0.35)):
    im = ImageOps.exif_transpose(Image.open(pad)).convert('RGBA')
    s = max(w / im.width, h / im.height)
    im = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    x = int((im.width - w) * focus[0]); y = int((im.height - h) * focus[1])
    return im.crop((x, y, x + w, y + h))


def ingekleurd(pad, kleur, breedte=None, hoogte=None):
    """zet een logo/masker (alpha) om naar één kleur"""
    im = Image.open(pad).convert('RGBA')
    if breedte:
        im = im.resize((int(breedte), int(im.height * breedte / im.width)), Image.LANCZOS)
    elif hoogte:
        im = im.resize((int(im.width * hoogte / im.height), int(hoogte)), Image.LANCZOS)
    vlak = Image.new('RGBA', im.size, kleur + (255,))
    vlak.putalpha(im.getchannel('A'))
    return vlak


def logo(img, x, y, breedte, kleur=WIT):
    lg = ingekleurd(A('logo.png'), kleur, breedte=breedte)
    img.alpha_composite(lg, (int(x), int(y)))
    return lg.size


def skyline(img, kleur=NACHTBLAUW, hoogte=None):
    w, h = img.size
    sk = ingekleurd(A('skyline.png'), kleur, breedte=w)
    if hoogte:
        sk = sk.resize((int(sk.width * hoogte / sk.height), int(hoogte)), Image.LANCZOS)
        sk = sk.crop(((sk.width - w) // 2, 0, (sk.width - w) // 2 + w, sk.height))
    img.alpha_composite(sk, (0, h - sk.height + 2))


def zaallijnen(img, kleur=ZAALLIJN, dekking=0.28, breedte=None, onder=0):
    w, h = img.size
    breedte = breedte or int(w * 1.2)
    c = ingekleurd(A('zaallijnen.png'), kleur, breedte=breedte)
    c = c.transpose(Image.FLIP_TOP_BOTTOM)
    c.putalpha(c.getchannel('A').point(lambda v: int(v * dekking)))
    img.alpha_composite(c, ((w - c.width) // 2, h - c.height + int(onder)))


def tekst(img, xy, s, rol, px, kleur=WIT, spatie=0.0, anker='la', hoofdletters=None):
    """tekst met optionele letterspatiëring (in em). anker: l/m/r + a/s/d (Pillow-ankers)"""
    d = ImageDraw.Draw(img)
    f = font(rol, px)
    if hoofdletters or (hoofdletters is None and rol.startswith(('kop', 'label', 'naam'))):
        s = s.upper()
    if not spatie:
        d.text(xy, s, font=f, fill=kleur + (255,) if len(kleur) == 3 else kleur, anchor=anker)
        return d.textlength(s, font=f)
    extra = spatie * px
    breedte = sum(d.textlength(ch, font=f) for ch in s) + extra * (len(s) - 1)
    x, y = xy
    if anker[0] == 'm':
        x -= breedte / 2
    elif anker[0] == 'r':
        x -= breedte
    for ch in s:
        d.text((x, y), ch, font=f, fill=kleur + (255,), anchor='l' + anker[1])
        x += d.textlength(ch, font=f) + extra
    return breedte


def breedte_van(s, rol, px, spatie=0.0):
    f = font(rol, px); d = ImageDraw.Draw(Image.new('L', (1, 1)))
    if rol.startswith(('kop', 'label', 'naam')):
        s = s.upper()
    return sum(d.textlength(ch, font=f) for ch in s) + spatie * px * (len(s) - 1)


def passend(s, rol, px, maxb, spatie=0.0, minimum=10):
    """grootste lettergrootte <= px waarbij s binnen maxb past"""
    while px > minimum and breedte_van(s, rol, px, spatie) > maxb:
        px -= 2
    return px


def omloop(s, rol, px, maxb):
    woorden, regels, r = s.split(), [], ''
    for wd in woorden:
        t = (r + ' ' + wd).strip()
        if breedte_van(t, rol, px) <= maxb:
            r = t
        else:
            regels.append(r); r = wd
    if r:
        regels.append(r)
    return regels


def alinea(img, x, y, s, rol, px, maxb, kleur=WIT, regelafstand=1.3, anker='la'):
    for i, r in enumerate(omloop(s, rol, px, maxb)):
        tekst(img, (x, y + i * px * regelafstand), r, rol, px, kleur, anker=anker, hoofdletters=rol.startswith(('kop', 'label')))
    return y + len(omloop(s, rol, px, maxb)) * px * regelafstand


def lijn(img, x0, y, x1, kleur=ZAALLIJN, dikte=3, dekking=0.45):
    d = ImageDraw.Draw(img)
    d.line((x0, y, x1, y), fill=kleur + (int(255 * dekking),), width=dikte)


def bovenbalk(img, links='logo', tag='#HVHELLAS', kleur=WIT, tagkleur=ZAALLIJN, competitielogo=None):
    w = img.width; u = w / 100
    if links == 'competitie':
        sch = Image.open(competitielogo or A('competitie-schild.png')).convert('RGBA')
        sch = sch.resize((int(10 * u), int(sch.height * 10 * u / sch.width)), Image.LANCZOS)
        img.alpha_composite(sch, (int(5 * u), int(4.4 * u)))
    elif links == 'logo':
        logo(img, 5 * u, 5 * u, 22 * u, kleur)
    if tag:
        tekst(img, (w - 5 * u, 7.4 * u), tag, 'label', 2.4 * u, tagkleur, spatie=0.08, anker='rm')


def fotocredit(img, s='Foto: IMV fotografie'):
    w, h = img.size; u = w / 100
    laag = Image.new('RGBA', (int(h * .5), int(3 * u)), (0, 0, 0, 0))
    tekst(laag, (0, laag.height // 2), s, 'label', 1.4 * u, (255, 255, 255), spatie=0.08, anker='lm')
    laag = laag.rotate(90, expand=True)
    laag.putalpha(laag.getchannel('A').point(lambda v: int(v * .7)))
    img.alpha_composite(laag, (int(w - 3.4 * u), int(h * .30)))


def schaduw_onder(img):
    return verloop(img, [(0, NACHTBLAUW, 185), (.24, NACHTBLAUW, 0), (.42, NACHTBLAUW, 0), (.70, NACHTBLAUW, 230), (1, NACHTBLAUW, 255)])


def klaar(img):
    return img.convert('RGB')


# ------------------------------------------------------------------ wedstrijd
def matchday(foto, team, thuis, uit, datum, tijd, hal='Hellas Hal', competitie='', kop='Matchday',
             credit='Foto: IMV fotografie', focus=(0.5, 0.25), competitielogo=None):
    """Aankondiging met volle foto, 1080x1350. Competitielogo linksboven (het schild)."""
    W, H = 1080, 1350; u = W / 100
    img = foto_vullend(foto, W, H, focus)
    schaduw_onder(img)
    bovenbalk(img, 'competitie', competitielogo=competitielogo)
    y = H - 5 * u
    y_cta = y - 2.4 * u
    lijn(img, 5 * u, y_cta - 2.4 * u, W - 5 * u)
    tekst(img, (5 * u, y_cta), f'{datum} · {tijd} · {hal}', 'label', 2.2 * u, WIT, 0.08, anker='ls')
    logo(img, W - 25 * u, y_cta - 7 * u, 20 * u)
    wedstrijd = f'{thuis} – {uit}'
    px = passend(wedstrijd, 'kop', 9.5 * u, 90 * u)
    y_team = y_cta - 7 * u
    tekst(img, (5 * u, y_team), wedstrijd, 'kop', px, WIT, anker='ls')
    y_kop = y_team - px * 1.05
    tekst(img, (4.4 * u, y_kop), kop, 'kop', passend(kop, 'kop', 21 * u, 90 * u), ZAALLIJN, anker='ls')
    kick = f'{team} · {competitie}' if competitie else team
    tekst(img, (5 * u, y_kop - 21 * u * .92), kick, 'label', 2.5 * u, ZAALLIJN, 0.14, anker='ls')
    if credit:
        fotocredit(img, credit)
    return klaar(img)


def matchday_tegels(team, thuis, uit, datum, tijd, hal, kop='Matchday', kicker='', tegenstander_logo=None,
                    competitielogo=None):
    """Aankondiging zonder foto (beker, derby, uit), 1080x1350: clubtegels dragen het beeld."""
    W, H = 1080, 1350; u = W / 100
    img = canvas(W, H, HELLASBLAUW)
    verloop(img, [(0, SIGNAALBLAUW, 255), (.46, HELLASBLAUW, 255), (1, NACHTBLAUW, 255)])
    zaallijnen(img, dekking=.22, onder=3 * u)
    bovenbalk(img, 'competitie', competitielogo=competitielogo)
    if kicker:
        tekst(img, (5 * u, 19 * u), kicker, 'label', 2.4 * u, WIT, 0.12, anker='ls')
    woorden = kop.split()
    px = 31 * u if len(woorden) <= 2 else 24 * u
    regels = woorden if len(woorden) == 2 else [kop]
    for i, r in enumerate(regels):
        tekst(img, (4 * u, 22 * u + (i + 1) * px * .8), r, 'kop', passend(r, 'kop', px, 92 * u), ZAALLIJN, anker='ls')
    y = 80 * u; t = 20 * u
    tegel = Image.new('RGBA', (int(t), int(t)), HELLASBLAUW + (255,))
    logo(tegel, t * .08, t * .31, t * .84)
    img.alpha_composite(tegel, (int(5 * u), int(y)))
    tekst(img, (5 * u + t + 3 * u, y + t / 2), 'vs', 'kop', 8 * u, WIT, anker='lm')
    x2 = 5 * u + t + 6 * u + breedte_van('vs', 'kop', 8 * u)
    if tegenstander_logo:
        tl = foto_vullend(tegenstander_logo, int(t), int(t), (.5, .5)) if not str(tegenstander_logo).lower().endswith('.png') else \
            Image.open(tegenstander_logo).convert('RGBA')
        vak = Image.new('RGBA', (int(t), int(t)), WIT + (255,))
        tl.thumbnail((int(t * .86), int(t * .86)))
        vak.alpha_composite(tl, ((vak.width - tl.width) // 2, (vak.height - tl.height) // 2))
        img.alpha_composite(vak, (int(x2), int(y)))
    else:
        d = ImageDraw.Draw(img); d.rectangle((x2, y, x2 + t, y + t), outline=ZAALLIJN + (160,), width=3)
        alinea(img, x2 + t / 2, y + t / 2 - 2 * u, uit, 'label', 2 * u, t * .85, ZAALLIJN, anker='ma')
    rx = W - 5 * u
    for i, r in enumerate([team, f'{datum} · {tijd}', hal]):
        tekst(img, (rx, y + 5 * u + i * 3.8 * u), r, 'label', 2.3 * u, ZAALLIJN, 0.08, anker='rs')
    tekst(img, (5 * u, H - 6 * u), f'{thuis} – {uit}', 'kop', passend(f'{thuis} – {uit}', 'kop', 7 * u, 90 * u), WIT, anker='ls')
    return klaar(img)


def uitslag(team, thuis, uit, score_thuis, score_uit, datum, hal='Hellas Hal', rust=None, doelpunten='',
            kop='Eindstand', competitielogo=None):
    """Uitslag zonder foto, 1080x1080. doelpunten: 'Olivier Beltman 9 · Thomas Beltman 8 · ...'"""
    W = H = 1080; u = W / 100
    img = canvas(W, H, NACHTBLAUW)
    verloop(img, [(0, NACHTBLAUW, 0), (.6, NACHTBLAUW, 0), (1, (10, 69, 133), 255)])
    zaallijnen(img, dekking=.3, onder=3 * u)
    bovenbalk(img, 'competitie', tag=None, competitielogo=competitielogo)
    tekst(img, (W / 2, 9 * u), kop, 'label', 3 * u, ZAALLIJN, 0.24, anker='ms')
    tekst(img, (W / 2, 14 * u), f'{team} · {datum} · {hal}', 'label', 2.1 * u, (220, 230, 242), 0.08, anker='ms')
    px = 36 * u
    tekst(img, (W / 2 - 5 * u, 50 * u), str(score_thuis), 'kop', px, WIT, anker='rs')
    tekst(img, (W / 2, 43 * u), '–', 'kop', 14 * u, ZAALLIJN, anker='ms')
    tekst(img, (W / 2 + 5 * u, 50 * u), str(score_uit), 'kop', px, ZAALLIJN, anker='ls')
    tekst(img, (W / 2 - 6 * u, 56 * u), thuis, 'label', passend(thuis, 'label', 3.1 * u, 38 * u, .08), WIT, 0.08, anker='rs')
    tekst(img, (W / 2 + 6 * u, 56 * u), uit, 'label', passend(uit, 'label', 3.1 * u, 38 * u, .08), ZAALLIJN, 0.08, anker='ls')
    if rust:
        tekst(img, (W / 2, 64 * u), f'Rust {rust}', 'label', 2.2 * u, ZAALLIJN, 0.08, anker='ms')
    if doelpunten:
        y = 70 * u
        for r in omloop(doelpunten, 'tekst', 2.7 * u, 76 * u):
            tekst(img, (W / 2, y), r, 'tekst', 2.7 * u, (235, 241, 248), anker='ma'); y += 2.7 * u * 1.45
    logo(img, 5 * u, H - 11 * u, 24 * u)
    tekst(img, (W - 5 * u, H - 6 * u), '#HVHELLAS', 'label', 2.3 * u, ZAALLIJN, 0.08, anker='rs')
    return klaar(img)


def opstelling(team, tegenstander, datum, hal, spelers, coach='', competitielogo=None):
    """Story 1080x1920. spelers: [(3, 'Jesse van der Linden'), ...] (max 16)."""
    W, H = 1080, 1920; u = W / 100
    img = canvas(W, H)
    verloop(img, [(0, SIGNAALBLAUW, 255), (.5, HELLASBLAUW, 255), (1, NACHTBLAUW, 255)])
    # verticaal woord met echo
    woord = 'OPSTELLING'
    px = 30 * u
    laag = Image.new('RGBA', (int(breedte_van(woord, 'kop', px)) + 20, int(px * 1.1)), (0, 0, 0, 0))
    tekst(laag, (0, px * .95), woord, 'kop', px, WIT, anker='ls')
    echo = Image.new('RGBA', laag.size, (0, 0, 0, 0))
    ImageDraw.Draw(echo).text((0, px * .95), woord, font=font('kop', px), fill=(0, 0, 0, 0), anchor='ls',
                              stroke_width=int(.3 * u), stroke_fill=ZAALLIJN + (170,))
    for l, x in ((echo, 19 * u), (laag, 3 * u)):
        r = l.rotate(90, expand=True)
        img.alpha_composite(r, (int(x), int(H - 27 * u - r.height)))
    if competitielogo is not False:
        sch = Image.open(competitielogo or A('competitie-schild.png')).convert('RGBA')
        sch = sch.resize((int(11 * u), int(sch.height * 11 * u / sch.width)), Image.LANCZOS)
        img.alpha_composite(sch, (int(6 * u), int(7 * u)))
    tekst(img, (W - 6 * u, 19 * u), team, 'kop', 13 * u, WIT, anker='rs')
    tekst(img, (W - 6 * u, 26 * u), f'vs {tegenstander}', 'kop', passend(f'vs {tegenstander}', 'kop', 6.6 * u, 50 * u), ZAALLIJN, anker='rs')
    tekst(img, (W - 6 * u, 30.5 * u), f'{datum} · {hal}', 'label', 2.3 * u, WIT, 0.08, anker='rs')
    y = 44 * u; stap = min(6.5 * u, 92 * u / max(len(spelers), 1))
    for nr, naam in spelers[:16]:
        tekst(img, (50 * u, y), str(nr), 'kop', 4.8 * u, ZAALLIJN, anker='rs')
        tekst(img, (52.5 * u, y), naam, 'naam', passend(naam, 'naam', 3.15 * u, 42 * u, .02), WIT, 0.02, anker='ls')
        y += stap
    if coach:
        tekst(img, (43 * u, y + 2 * u), f'Coach · {coach}', 'label', 1.9 * u, ZAALLIJN, 0.08, anker='ls')
    logo(img, W - 48 * u, H - 16.4 * u, 42 * u)
    tekst(img, (6 * u, H - 8.4 * u), '#HVHELLAS', 'label', 2.3 * u, ZAALLIJN, 0.08, anker='ls')
    return klaar(img)


def live(team, thuis, uit, score_thuis, score_uit, moment='Rust', hal='Hellas Hal',
         regel='Volg de stand in de HandbalNL-app.'):
    """Live-story 1080x1920 (rust, eindstand)."""
    W, H = 1080, 1920; u = W / 100
    img = canvas(W, H, NACHTBLAUW)
    d = ImageDraw.Draw(img)
    pw = breedte_van('LIVE', 'label', 2.6 * u, .08) + 9 * u
    d.rounded_rectangle((6 * u, 7 * u, 6 * u + pw, 12.4 * u), radius=3 * u, fill=WIT + (255,))
    d.ellipse((8.2 * u, 8.8 * u, 10 * u, 10.6 * u), fill=SIGNAALBLAUW + (255,))
    tekst(img, (11.4 * u, 9.7 * u), 'LIVE', 'label', 2.6 * u, NACHTBLAUW, .08, anker='lm')
    tekst(img, (W - 6 * u, 9.7 * u), f'{team} · {hal}', 'label', 2.3 * u, ZAALLIJN, .08, anker='rm')
    tekst(img, (W / 2, 54 * u), moment, 'label', 4 * u, ZAALLIJN, .3, anker='ms')
    s = f'{score_thuis}–{score_uit}'
    tekst(img, (W / 2, 96 * u), s, 'kop', passend(s, 'kop', 44 * u, 90 * u), WIT, anker='ms')
    tekst(img, (10 * u, 104 * u), thuis, 'label', 3.4 * u, WIT, .08, anker='ls')
    tekst(img, (W - 10 * u, 104 * u), uit, 'label', 3.4 * u, WIT, .08, anker='rs')
    if regel:
        alinea(img, W / 2, H - 22 * u, regel, 'tekst', 3.4 * u, 80 * u, (230, 238, 247), anker='ma')
    lw = 30 * u
    logo(img, (W - lw) / 2, H - 12 * u, lw)
    return klaar(img)


WINST, VERLIES = (34, 177, 110), (229, 72, 77)


def resultaat(wedstrijd, stand):
    """'W', 'V' of 'G' vanuit Hellas gezien ('Hellas – Achilles', '32–29'); None als het niet te bepalen is."""
    import re
    kanten = re.split(r'\s+[–-]\s+', wedstrijd.strip(), maxsplit=1)
    goals = re.findall(r'\d+', stand)
    if len(kanten) != 2 or len(goals) < 2:
        return None
    thuis_h, uit_h = ('hellas' in kanten[0].lower()), ('hellas' in kanten[1].lower())
    if thuis_h == uit_h:                          # geen Hellas of Hellas tegen Hellas
        return None
    a, b = int(goals[0]), int(goals[1])
    if a == b:
        return 'G'
    return 'W' if (a > b) == thuis_h else 'V'


def _uitslagbolletje(img, letter, cx, cy, r):
    kleur = {'W': WINST, 'V': VERLIES, 'G': ZAALLIJN}[letter]
    ImageDraw.Draw(img).ellipse((cx - r, cy - r, cx + r, cy + r), fill=kleur + (255,))
    tekst(img, (cx, cy + r * .06), letter, 'label2', r * 1.15, NACHTBLAUW if letter == 'G' else WIT, anker='mm')


def _lijst(kicker, kop, sub, regels, voet, score=False):
    W, H = 1080, 1350; u = W / 100
    img = canvas(W, H)
    verloop(img, [(0, HELLASBLAUW, 255), (.6, (0, 74, 146), 255), (1, (0, 59, 117), 255)])
    bovenbalk(img)
    tekst(img, (5 * u, 21 * u), kicker, 'label', 2.5 * u, ZAALLIJN, .14, anker='ls')
    tekst(img, (5 * u, 34 * u), kop, 'kop', passend(kop, 'kop', 15 * u, 90 * u), WIT, anker='ls')
    tekst(img, (5 * u, 39 * u), sub, 'label', 2.5 * u, WIT, .14, anker='ls')
    y = 52 * u; rh = 8.4 * u
    lijn(img, 5 * u, y, W - 5 * u, dekking=.3, dikte=2)
    if score:                                      # bolletjes in één kolom, links van de breedste stand
        x_bol = W - 5 * u - max(breedte_van(r[2], 'kop', 6 * u) for r in regels) - 4.4 * u if regels else 0
    for r in regels:
        m = y + rh / 2
        if score:   # (team, wedstrijd, score)
            tekst(img, (5 * u, m), r[0], 'kop', 4.6 * u, WIT, anker='lm')
            tekst(img, (18 * u, m), r[1], 'tekst', passend(r[1], 'tekst', 3.2 * u, 48 * u), WIT, anker='lm')
            uit = resultaat(r[1], r[2])            # W/V/G-bolletje voor de stand, vanuit Hellas gezien
            tekst(img, (W - 5 * u, m), r[2], 'kop', 6 * u, WIT if uit == 'W' else ZAALLIJN, anker='rm')
            if uit:
                _uitslagbolletje(img, uit, x_bol, m, 2.2 * u)
        else:       # (dag tijd, team, tegenstander, thuis/uit)
            tekst(img, (5 * u, m), r[0], 'kop', 4.6 * u, WIT, anker='lm')
            tekst(img, (20 * u, m), r[1], 'kop', 4.6 * u, WIT, anker='lm')
            tekst(img, (33 * u, m), r[2], 'tekst', passend(r[2], 'tekst', 3.2 * u, 46 * u), WIT, anker='lm')
            tekst(img, (W - 5 * u, m), r[3], 'label', 2.1 * u, ZAALLIJN, .08, anker='rm')
        y += rh
        lijn(img, 5 * u, y, W - 5 * u, dekking=.3, dikte=2)
    tekst(img, (5 * u, H - 19 * u), voet, 'label', 2.1 * u, ZAALLIJN, .08, anker='ls')
    # Hoofdsponsor Bidfood rechts naast de dagkop (uitslagen en programma); vrij van lijst en legenda
    bf = ingekleurd(A('bidfood.png'), WIT, breedte=int(20 * u))
    img.alpha_composite(bf, (int(W - 5 * u - bf.width), int(34 * u - bf.height * .9)))
    if score and any(resultaat(r[1], r[2]) for r in regels):   # legenda rechts op de regel van de datum
        x = W - 5 * u; cy = 38.1 * u
        for letter, woord in (('G', 'Gelijk'), ('V', 'Verlies'), ('W', 'Winst')):
            x -= breedte_van(woord, 'label', 1.8 * u, .08)
            tekst(img, (x, cy), woord, 'label', 1.8 * u, ZAALLIJN, .08, anker='lm')
            x -= 4 * u
            _uitslagbolletje(img, letter, x + 1.4 * u, cy, 1.4 * u)
            x -= 2.8 * u
    skyline(img, NACHTBLAUW)
    return klaar(img)


def programma(regels, sub, kop='Dit weekend', voet='Alle wedstrijden in de HandbalNL-app'):
    """Weekendprogramma 1080x1350. regels: [('ZA 19:00', 'HS1', 'Houten', 'Thuis'), ...] max 7"""
    return _lijst('Weekendprogramma', kop, sub, regels[:7], voet)


def uitslagen(regels, sub, kop='Het weekend', voet='Swipe voor de verslagen →'):
    """Weekenduitslagen 1080x1350. regels: [('HS1', 'Hellas – Houten', '40–22'), ...] max 7"""
    return _lijst('Uitslagen', kop, sub, regels[:7], voet, score=True)


def man_van_de_wedstrijd(naam, nummer, stat, wedstrijd, team='HS1', titel='Man van de wedstrijd'):
    """1080x1350 met goud (goud alleen voor MVP en prijzen). titel ook 'Vrouw van de wedstrijd'."""
    W, H = 1080, 1350; u = W / 100
    img = canvas(W, H, NACHTBLAUW)
    laag = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(laag).text((W + 4 * u, 8 * u), str(nummer), font=font('kop', 98 * u), fill=(0, 0, 0, 0), anchor='ra',
                              stroke_width=int(.5 * u), stroke_fill=GOUD + (255,))
    img.alpha_composite(laag)
    bovenbalk(img, tagkleur=GOUD)
    y = H - 5 * u
    lijn(img, 5 * u, y - 4.6 * u, W - 5 * u)
    tekst(img, (5 * u, y - 2.2 * u), wedstrijd, 'label', 2.2 * u, WIT, .08, anker='ls')
    tekst(img, (W - 5 * u, y - 2.2 * u), f'{team} · #{nummer}', 'label', 2.2 * u, WIT, .08, anker='rs')
    tekst(img, (5 * u, y - 7.5 * u), stat, 'kop', 9 * u, GOUD, anker='ls')
    delen = naam.split(' ', 1)
    tekst(img, (5 * u, y - 17 * u), delen[-1], 'kop', passend(delen[-1], 'kop', 13 * u, 90 * u), WIT, anker='ls')
    if len(delen) > 1:
        tekst(img, (5 * u, y - 28.5 * u), delen[0], 'kop', 13 * u, WIT, anker='ls')
    tekst(img, (5 * u, y - 41 * u), titel, 'label', 2.5 * u, GOUD, .14, anker='ls')
    return klaar(img)


# ------------------------------------------------------------------ alles buiten de wedstrijd
def fotopost(foto, kicker, kop, tekst_=None, cta=None, regels=None, credit=None, focus=(0.5, 0.35)):
    """Algemene post met foto, 1080x1350: speler uitgelicht, oproepen, meetrainen, nieuws.
    regels: [('F-jeugd · 2016–2017', 'MA 17:00'), ...] voor een klein schema."""
    W, H = 1080, 1350; u = W / 100
    img = foto_vullend(foto, W, H, focus)
    schaduw_onder(img)
    bovenbalk(img)
    y = H - 5 * u
    if cta:
        tekst(img, (5 * u, y), cta, 'label', 2.2 * u, WIT, .08, anker='ls')
        y -= 2.4 * u; lijn(img, 5 * u, y, W - 5 * u); y -= 3 * u
    if regels:
        for a, b in reversed(regels):
            tekst(img, (5 * u, y), a, 'label', 2.3 * u, WIT, .08, anker='ls')
            tekst(img, (W - 5 * u, y), b, 'label', 2.3 * u, ZAALLIJN, .08, anker='rs')
            y -= 1.4 * u; lijn(img, 5 * u, y, W - 5 * u, dekking=.3, dikte=2); y -= 3.2 * u
    if tekst_:
        rg = omloop(tekst_, 'tekst', 3.1 * u, 88 * u)
        for r in reversed(rg):
            tekst(img, (5 * u, y), r, 'tekst', 3.1 * u, (240, 244, 250), anker='ls'); y -= 3.1 * u * 1.38
        y -= 1 * u
    if regels and not tekst_:
        y -= 1.5 * u
    kr = omloop(kop, 'kop', 12 * u, 90 * u)
    for r in reversed(kr):
        tekst(img, (5 * u, y), r, 'kop', 12 * u, WIT, anker='ls'); y -= 12 * u * .88
    tekst(img, (5 * u, y - .6 * u), kicker, 'label', 2.5 * u, ZAALLIJN, .14, anker='ls')
    if credit:
        fotocredit(img, credit)
    return klaar(img)


def fotopost_breed(foto, kicker, kop, tekst_=None, cta=None, credit=None, focus=(0.5, 0.35)):
    """Nieuws horizontaal, 1920x1080 (16:9): zelfde opbouw als fotopost (foto vullend, logo en #HVHELLAS
    bovenin, label, kop en tekst linksonder), voor Facebook, LinkedIn en een liggende Instagram-post."""
    W, H = 1920, 1080; u = H / 100                 # zelfde maat als de staande versie (1080 breed)
    img = foto_vullend(foto, W, H, focus)
    verloop(img, [(0, NACHTBLAUW, 175), (.2, NACHTBLAUW, 0), (.45, NACHTBLAUW, 0), (.78, NACHTBLAUW, 215), (1, NACHTBLAUW, 245)])
    verloop(img, [(0, NACHTBLAUW, 150), (.55, NACHTBLAUW, 40), (.8, NACHTBLAUW, 0)], 'h')   # leesbaar links
    logo(img, 4 * u, 4 * u, 20 * u, WIT)
    tekst(img, (W - 4 * u, 6.6 * u), '#HVHELLAS', 'label', 2.2 * u, ZAALLIJN, spatie=0.08, anker='rm')
    mb = W * .58                                    # tekstkolom links, foto blijft rechts vrij
    y = H - 5 * u
    if cta:
        tekst(img, (4 * u, y), cta, 'label', 2.1 * u, WIT, .08, anker='ls')
        y -= 2.3 * u; lijn(img, 4 * u, y, 4 * u + mb); y -= 3 * u
    if tekst_:
        for r in reversed(omloop(tekst_, 'tekst', 3 * u, mb)):
            tekst(img, (4 * u, y), r, 'tekst', 3 * u, (240, 244, 250), anker='ls'); y -= 3 * u * 1.38
        y -= 1 * u
    for r in reversed(omloop(kop, 'kop', 11 * u, mb)):
        tekst(img, (4 * u, y), r, 'kop', 11 * u, WIT, anker='ls'); y -= 11 * u * .88
    tekst(img, (4 * u, y - .6 * u), kicker, 'label', 2.4 * u, ZAALLIJN, .14, anker='ls')
    if credit:
        fotocredit(img, credit)
    return klaar(img)


def speler_uitgelicht(foto, naam, citaat, onderschrift, pagina='1 / 4 →', credit='Foto: IMV fotografie', focus=(0.5, 0.2)):
    """Eerste slide van een carrousel, 1080x1350. citaat zonder aanhalingstekens."""
    return fotopost(foto, 'Speler uitgelicht', naam, f'„{citaat}”', cta=f'{onderschrift}      {pagina}', credit=credit, focus=focus)


def mededeling(kop, tekst_, cta='', kicker='Mededeling'):
    """Lichte informatieve post, 1080x1080 (training vervalt, hal dicht, app, enz.)."""
    W = H = 1080; u = W / 100
    img = canvas(W, H, ZAALLIJN)
    bovenbalk(img, kleur=NACHTBLAUW, tagkleur=HELLASBLAUW)
    d = ImageDraw.Draw(img)
    d.ellipse((6 * u, 21 * u, 18 * u, 33 * u), fill=NACHTBLAUW + (255,))
    tekst(img, (12 * u, 27.4 * u), 'i', 'kop', 8 * u, ZAALLIJN, anker='mm', hoofdletters=False)
    tekst(img, (6 * u, 42 * u), kicker, 'label', 2.5 * u, HELLASBLAUW, .14, anker='ls')
    y = 46 * u
    for r in omloop(kop, 'kop', 10 * u, 88 * u):
        y += 10 * u * .88; tekst(img, (6 * u, y), r, 'kop', 10 * u, NACHTBLAUW, anker='ls')
    alinea(img, 6 * u, y + 3 * u, tekst_, 'tekst', 3.6 * u, 88 * u, NACHTBLAUW, 1.38)
    if cta:
        lijn(img, 6 * u, H - 10 * u, W - 6 * u, NACHTBLAUW, dekking=.25)
        tekst(img, (6 * u, H - 6 * u), cta, 'label', 2.2 * u, NACHTBLAUW, .08, anker='ls')
    return klaar(img)


def partner(sponsorlogo, tekst_, cta='Partner worden? hellashandbal.nl/sponsoren', kicker='Partner in beeld'):
    """Partner in beeld, 1080x1080. Logo altijd op een witte kaart, in eigen kleuren."""
    W = H = 1080; u = W / 100
    img = canvas(W, H, HELLASBLAUW)
    bovenbalk(img)
    tekst(img, (6 * u, 22 * u), kicker, 'label', 2.5 * u, ZAALLIJN, .14, anker='ls')
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((14 * u, 28 * u, 86 * u, 62 * u), radius=1.2 * u, fill=WIT + (255,))
    sl = Image.open(sponsorlogo).convert('RGBA'); sl.thumbnail((int(56 * u), int(26 * u)), Image.LANCZOS)
    img.alpha_composite(sl, (int(50 * u - sl.width / 2), int(45 * u - sl.height / 2)))
    y = H - 5 * u
    tekst(img, (6 * u, y), cta, 'label', 2.2 * u, WIT, .08, anker='ls')
    lijn(img, 6 * u, y - 2.4 * u, W - 6 * u)
    rg = omloop(tekst_, 'tekst', 3.1 * u, 88 * u); y -= 6 * u
    for r in reversed(rg):
        tekst(img, (6 * u, y), r, 'tekst', 3.1 * u, (240, 244, 250), anker='ls'); y -= 3.1 * u * 1.38
    return klaar(img)


def linkbeeld(foto, kicker, kop, tekst_, url='hellashandbal.nl', focus=(0.5, 0.4)):
    """Beeld bij een link op Facebook/LinkedIn, 1200x628: foto links, blauw vlak rechts."""
    W, H = 1200, 628; u = W / 100
    img = canvas(W, H, HELLASBLAUW)
    img.alpha_composite(foto_vullend(foto, int(54 * u), H, focus), (0, 0))
    x = 54 * u + 3.8 * u; mb = W - x - 3.8 * u
    tekst(img, (x, 4 * u + 1.5 * u), kicker, 'label', 1.45 * u, ZAALLIJN, .14, anker='ls')
    y = 8 * u
    for r in omloop(kop, 'kop', 5.4 * u, mb):
        y += 5.4 * u * .9; tekst(img, (x, y), r, 'kop', 5.4 * u, WIT, anker='ls')
    alinea(img, x, y + 2 * u, tekst_, 'tekst', 1.75 * u, mb, (240, 244, 250), 1.4)
    lijn(img, x, H - 7.6 * u, W - 3.8 * u)
    tekst(img, (x, H - 4 * u), url, 'label', 1.3 * u, WIT, .08, anker='ls')
    logo(img, W - 3.8 * u - 12 * u, H - 7 * u, 12 * u)
    return klaar(img)


# ------------------------------------------------------------------ voorbeeld
def demo(uitmap='.', foto=None):
    """Maakt van elke template een voorbeeld. foto: pad naar een actiefoto (optioneel)."""
    os.makedirs(uitmap, exist_ok=True)
    out = {}
    out['uitslag'] = uitslag('HS1', 'Hellas', 'Houten', 40, 22, 'ZA 26 SEP', rust='20–12',
                             doelpunten='Olivier Beltman 9 · Thomas Beltman 8 · Kevin Pronk 7 · Thierry van Zielst 6')
    out['opstelling'] = opstelling('HS1', 'Houten', 'ZA 26 SEP', 'Hellas Hal',
                                   [(3, 'Jesse van der Linden'), (4, 'Olivier Beltman'), (10, 'Michael Pronk'), (11, 'Thomas Beltman'),
                                    (17, 'Kevin Pronk'), (23, 'Thierry van Zielst'), (33, 'Dave Pesch')], coach='Céline Michielsen')
    out['live'] = live('HS1', 'Hellas', 'Houten', 20, 12)
    out['programma'] = programma([('ZA 19:00', 'HS1', 'Houten', 'Thuis')], '26–27 september')
    out['uitslagen'] = uitslagen([('HS1', 'Hellas – Houten', '40–22')], '26–27 september')
    out['mvp'] = man_van_de_wedstrijd('Olivier Beltman', 4, '9 goals', 'Hellas – Houten 40–22')
    out['mededeling'] = mededeling('Programma en uitslagen in de app',
                                   'Tijdelijk staan het programma en de uitslagen alleen in de HandbalNL-app.',
                                   'Vragen? secretariaat@hellashandbal.nl')
    out['partner'] = partner(A('bidfood.png'), 'Bidfood staat op onze shirts. Dank voor de steun.')
    out['derby'] = matchday_tegels('HS2', 'Hellas', 'WHC/Hercules', 'DO 24 SEP', '21:10', 'Sporthal Boswijk',
                                   kop='Derby time', kicker='Beker-kwalificatie · kwartfinale')
    if foto:
        out['matchday'] = matchday(foto, 'HS1', 'Hellas', 'Houten', 'ZA 26 SEP', '19:00', competitie='Next Handball League')
        out['oproep'] = fotopost(foto, 'Proeftraining', 'Kom een keer meetrainen',
                                 regels=[('F-jeugd · 2016–2017', 'MA 17:00'), ('E-jeugd · 2014–2015', 'WO 17:00')],
                                 cta='hellashandbal.nl/lidmaatschap')
        out['link'] = linkbeeld(foto, 'Clubnieuws', 'Samen sterk aan de Laan van Poot',
                                'Hellas deelt de kantine en kleedkamers met buurman Haag Atletiek.')
    for k, im in out.items():
        im.save(os.path.join(uitmap, f'voorbeeld-{k}.png'))
    return sorted(out)


# ================================================================== de vier leidende formats
# 'huidig'   = precies zoals de posts nu op @hvhellas staan (Anna's opmaak)
# 'suggestie' = dezelfde opzet in de nieuwe huisstijl
ELEKTRISCH = (9, 4, 255)          # het felle blauw uit de huidige posts
SCOREBLAUW = (0, 72, 174)
TEGELBLAUW = (13, 94, 175)
_FONTS.update({'anton': 'Anton-Regular.ttf', 'pop6': 'Poppins-SemiBold.ttf', 'pop7': 'Poppins-Bold.ttf',
               'pop8': 'Poppins-ExtraBold.ttf', 'din': 'BarlowCondensed-Bold.ttf', 'din5': 'BarlowCondensed-Medium.ttf', 'din6': 'BarlowCondensed-SemiBold.ttf'})


def _ruw(img, xy, s, rol, px, kleur=WIT, spatie=0.0, anker='la', omlijning=0, alpha=255):
    """tekst zonder automatische hoofdletters, optioneel alleen omlijnd"""
    laag = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(laag); f = font(rol, px)
    x, y = xy; extra = spatie * px
    breed = sum(d.textlength(c, font=f) for c in s) + extra * (len(s) - 1)
    if anker[0] == 'm': x -= breed / 2
    elif anker[0] == 'r': x -= breed
    for c in s:
        if omlijning:
            d.text((x, y), c, font=f, fill=(0, 0, 0, 0), anchor='l' + anker[1], stroke_width=omlijning, stroke_fill=kleur + (alpha,))
        else:
            d.text((x, y), c, font=f, fill=kleur + (alpha,), anchor='l' + anker[1])
        x += d.textlength(c, font=f) + extra
    img.alpha_composite(laag)
    return breed


def _tegel(inhoud, maat, kleur=TEGELBLAUW):
    """vierkante clubtegel: inhoud = 'hellas' of pad naar een logo (png/jpg)"""
    t = Image.new('RGBA', (int(maat), int(maat)), kleur + (255,))
    if inhoud == 'hellas':
        logo(t, maat * .06, maat * .3, maat * .88)
    else:
        lg = Image.open(inhoud).convert('RGBA')
        if lg.getchannel('A').getextrema()[0] == 255:      # geen transparantie: vul de tegel
            return lg.resize((int(maat), int(maat)), Image.LANCZOS)
        lg.thumbnail((int(maat * .86), int(maat * .86)), Image.LANCZOS)
        t = Image.new('RGBA', (int(maat), int(maat)), (255, 255, 255, 255))
        t.alpha_composite(lg, ((t.width - lg.width) // 2, (t.height - lg.height) // 2))
    return t


def _anna_verloop(img, sterkte=1.0):
    """fel blauw links, naar rechts lichter en doorschijnend over de foto"""
    return verloop(img, [(0, ELEKTRISCH, int(255 * sterkte)), (.22, (40, 38, 250), int(215 * sterkte)),
                         (.55, (95, 95, 245), int(150 * sterkte)), (1, (170, 180, 235), int(120 * sterkte))], 'h')


def opstelling_huidig(spelers, tegenstander_logo, foto=None, hashtag='#HVHELLAS', sponsorlogo=None,
                      sponsorlabel='Wedstrijdsponsor'):
    """Huidige opstellingspost (1080x1350). spelers: [(3, 'Jesse van der Linden'), (None, 'Mees'), ...]
    max 20, gesorteerd op rugnummer; zonder nummer staat alleen de naam er (onderaan). Vanaf 15 spelers
    schuiven de regels dichter op; een lange naam schuift de lijst naar links, alle regels even groot.
    sponsorlogo: wedstrijdsponsor rechtsonder (zoals matchday-stijl 'skyline'): donkere overloop, label en het
    logo groot in wit; de lijst eindigt dan hoger."""
    W, H = 1080, 1350
    img = foto_vullend(foto, W, H, (.6, .4)) if foto else canvas(W, H, (120, 130, 220))
    img = img.filter(ImageFilter.GaussianBlur(2))
    _anna_verloop(img)
    woord, px = 'OPSTELLING', 250
    for dx, dy, omlijn, a in ((150, -75, 5, 170), (0, 0, 0, 255)):
        laag = Image.new('RGBA', (1300, 300), (0, 0, 0, 0))
        _ruw(laag, (0, 240), woord, 'anton', px, WIT, anker='ls', omlijning=omlijn, alpha=a)
        if omlijn:   # echo vervaagt naar beneden (na rotatie: naar links)
            m = Image.linear_gradient('L').rotate(90).resize(laag.size)
            laag.putalpha(Image.composite(laag.getchannel('A'), Image.new('L', laag.size, 0), m))
        r = laag.rotate(90, expand=True)
        img.alpha_composite(r, (int(40 + dx), int(H - 20 - r.height + dy)))
    t = 148
    img.alpha_composite(_tegel('hellas', t), (W - 55 - 2 * t, 0))
    img.alpha_composite(_tegel(tegenstander_logo, t), (W - 55 - t, 0))
    # Op rugnummer (laag -> hoog, zonder nummer onderaan); drie vaste kolommen: nummer | streepje | naam.
    def _nr(x):
        try:
            return int(x)
        except (TypeError, ValueError):
            return None
    rijen = sorted(((_nr(nr), str(naam).upper()) for nr, naam in list(spelers)[:20]),
                   key=lambda r: (r[0] is None, r[0] if r[0] is not None else 0))
    if sponsorlogo:                                 # lijst eindigt boven het sponsorblok
        stap = min(72, (1050 - 302) / max(len(rijen) - 1, 1))
    else:
        stap = 72 if len(rijen) <= 14 else (1190 - 302) / (len(rijen) - 1)   # laatste regel boven de hashtag
    px = min(32, int(stap * .6))
    rechts = W - 55
    def maten(px):
        nb = max([breedte_van(str(n), 'pop6', px, .03) for n, _ in rijen if n is not None] or [0])
        db = breedte_van('-', 'pop6', px, .03)
        gat = px * .45
        kol = nb + gat + db + gat if nb else 0
        return nb, gat, kol, kol + max(breedte_van(m, 'pop6', px, .03) for _, m in rijen)
    nb, gat, kol, nodig = maten(px)
    x0 = 517
    if x0 + nodig > rechts:                     # lange naam: lijst schuift naar links (niet over de kop)
        x0 = max(330, rechts - nodig)
    while x0 + nodig > rechts and px > 20:      # past het dan nog niet: alle regels even kleiner
        px -= 1
        nb, gat, kol, nodig = maten(px)
    y = 302
    for nr, naam in rijen:
        if nr is not None:
            _ruw(img, (x0, y), str(nr), 'pop6', px, WIT, .03, anker='ls')
            _ruw(img, (x0 + nb + gat, y), '-', 'pop6', px, WIT, .03, anker='ls')
        _ruw(img, (x0 + kol, y), naam, 'pop6', px, WIT, .03, anker='ls')
        y += stap
    if sponsorlogo:                                 # rechtsonder: label + groot wit logo, hashtag eronder
        cx = (517 + W - 55) / 2
        _label(img, (cx, 1128), sponsorlabel, 26, lijnen=70)
        lg = _wit_logo(sponsorlogo, 440, 100)
        img.alpha_composite(lg, (int(cx - lg.width / 2), int(1150 + (100 - lg.height) / 2)))
        _ruw(img, (W - 63, H - 52), hashtag, 'pop7', 30, WIT, .01, anker='rs')
    else:
        _ruw(img, (W - 63, H - 90), hashtag, 'pop7', 37, WIT, .01, anker='rs')
    return klaar(img)


def matchday_sponsor(foto, tegenstander_logo, sponsorlogo, kop='MATCHDAY', thuis=True, soort='competitie',
                     competitie='Next Handball League', seizoen='2026/27', speelronde=None, ronde=None, hal=None,
                     dag='ZATERDAG', tijd='19:00', kopregel=None, focus=(.5, .4), formaat=(1080, 1350),
                     label='Wedstrijdsponsor'):
    """Next match / matchday met wedstrijdsponsor. Drie lagen: lichte kopbalk (donkerblauwe kop + wedstrijdregel),
    de foto zonder tekst erover, en een donkerblauw vlak met beide clubs en groot het logo van de sponsor.
    formaat: (1080, 1350) voor 4:5 of (1080, 1080) voor vierkant."""
    W, H = formaat; sq = H <= W
    LICHT = (241, 245, 252)
    if hal is None:
        hal = 'Hellas Hal' if thuis else 'uit'
    is_beker = soort == 'beker' or 'beker' in (competitie or '').lower()
    kopregel = (kopregel or kopregel_maken('beker' if is_beker else 'competitie', competitie, seizoen,
                                           speelronde, ronde, hal, dag, tijd)).upper()
    tb = 280 if sq else 310                         # kopbalk
    pb = H - (370 if sq else 450)                   # einde foto, begin sponsorvlak
    img = Image.new('RGBA', (W, H), LICHT + (255,))
    # kopbalk: logo links, #HVHELLAS rechts, kop en wedstrijdregel
    logo(img, 54, 28, 118, HELLASBLAUW)
    _ruw(img, (W - 54, 52), '#HVHELLAS', 'din', 26, HELLASBLAUW, .04, anker='rm')
    k_img = Image.new('RGBA', (3600, 460), (0, 0, 0, 0))
    _ruw(k_img, (0, 400), kop.upper(), 'din5', 560, NACHTBLAUW, .02, anker='ls')
    k_img = k_img.crop(k_img.getbbox())
    kh = 112 if sq else 150
    s_ = min(kh / k_img.height, (W - 108) / k_img.width)
    k_img = k_img.resize((round(k_img.width * s_), round(k_img.height * s_)), Image.LANCZOS)
    img.alpha_composite(k_img, ((W - k_img.width) // 2, tb - 58 - k_img.height))
    _ruw(img, (W / 2, tb - 22), kopregel, 'din', passend(kopregel, 'din', 30, W - 108), HELLASBLAUW, .03, anker='ms')
    # foto
    img.alpha_composite(foto_vullend(foto, W, pb - tb, focus), (0, tb))
    # sponsorvlak
    vlak = Image.new('RGBA', (W, H - pb), NACHTBLAUW + (255,))
    verloop(vlak, [(0, NACHTBLAUW, 255), (1, (0, 62, 122), 255)])
    img.alpha_composite(vlak, (0, pb))
    d = ImageDraw.Draw(img)
    d.line((0, pb, W, pb), fill=ZAALLIJN + (255,), width=4)
    t = 118 if sq else 140                          # clubs: thuisploeg links
    links, rechts = ('hellas', tegenstander_logo) if thuis else (tegenstander_logo, 'hellas')
    y_t = pb + (34 if sq else 44)
    img.alpha_composite(_tegel(links, t), (int(W / 2 - 56 - t), y_t))
    img.alpha_composite(_tegel(rechts, t), (int(W / 2 + 56), y_t))
    _ruw(img, (W / 2, y_t + t / 2 + 12), 'VS', 'din5', 40, ZAALLIJN, .04, anker='ms')
    y_l = y_t + t + (46 if sq else 62)              # label met lijntjes
    lab = label.upper()
    lw = breedte_van(lab, 'din', 26, .14)
    _ruw(img, (W / 2, y_l), lab, 'din', 26, ZAALLIJN, .14, anker='ms')
    for x0, x1 in ((W / 2 - lw / 2 - 150, W / 2 - lw / 2 - 24), (W / 2 + lw / 2 + 24, W / 2 + lw / 2 + 150)):
        d.line((x0, y_l - 9, x1, y_l - 9), fill=ZAALLIJN + (200,), width=2)
    sl = Image.open(sponsorlogo).convert('RGBA')
    bb = sl.getbbox(); sl = sl.crop(bb) if bb else sl
    wit = Image.new('RGBA', sl.size, WIT + (255,)); wit.putalpha(sl.getchannel('A'))
    sw = 380 if sq else 440
    sh_max = H - (y_l + 24) - (34 if sq else 50)
    s2 = min(sw / wit.width, sh_max / wit.height)
    wit = wit.resize((round(wit.width * s2), round(wit.height * s2)), Image.LANCZOS)
    img.alpha_composite(wit, ((W - wit.width) // 2, int(y_l + 24 + (sh_max - wit.height) / 2)))
    return klaar(img)


_FONTS.update({'squada': 'SquadaOne-Regular.ttf', 'sign': 'MrsSaintDelafield-Regular.ttf'})


def _teko(px):
    f = ImageFont.truetype(F('Teko-Variable.ttf'), int(px))
    f.set_variation_by_name('Bold')
    return f


def _naamlabel(naam):
    """('vd ', 'LINDEN') voor 'Jesse van der Linden'; tussenvoegsel klein zoals op het oude selectiebeeld."""
    delen = naam.split()
    if len(delen) == 1:
        return '', naam.upper()
    # tussenvoegsels direct na de voornaam; alles daarna is de achternaam (ook 'Bergen en Henegouwen')
    tv, i = [], 1
    while i < len(delen) - 1 and delen[i].lower() in ('van', 'de', 'der', 'den', 'het', 'ter', 'te', 'ten'):
        tv.append(delen[i].lower()); i += 1
    kort = {'van der': 'vd', 'van den': 'vd', 'van de': 'vd', 'van': 'v', 'de': 'de', 'den': 'den', 'ter': 'ter', 'ten': 'ten'}
    t = ' '.join(tv)
    return ((kort.get(t, t) + ' ') if t else ''), ' '.join(delen[i:]).upper()


def _vlag_achtergrond(W, H):
    """Blauwe shirtstof met een golvende crèmekleurige Hellas-vlag (zoals het oude selectiebeeld)."""
    import random
    rnd = random.Random(7)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    verloop(img, [(0, (8, 58, 140), 255), (.5, (14, 82, 178), 255), (1, (6, 48, 120), 255)])
    # stofstructuur: fijne diagonale ribbels + ruis
    tex = Image.new('L', (W, H), 128); d = ImageDraw.Draw(tex)
    for x in range(-H, W, 7):
        d.line((x, 0, x + H, H), fill=150, width=2)
    tex = tex.filter(ImageFilter.GaussianBlur(1.2))
    ruis = Image.effect_noise((W, H), 22).filter(ImageFilter.GaussianBlur(.8))
    tex = Image.blend(tex, ruis, .5)
    licht = Image.new('RGBA', (W, H), WIT + (0,)); licht.putalpha(tex.point(lambda v: max(0, v - 128) // 3))
    donker = Image.new('RGBA', (W, H), (0, 0, 0, 0)); donker.putalpha(tex.point(lambda v: max(0, 128 - v) // 2))
    img.alpha_composite(licht); img.alpha_composite(donker)
    # vlag: brede crèmekleurige baan met golvende randen, schuin door het beeld, met plooien
    vlag = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    m = Image.new('L', (W, H), 0); md = ImageDraw.Draw(m)
    boven, onder = [], []
    for x in range(-40, W + 41, 8):
        t = x / W
        y0 = H * (.30 + .10 * t) + 46 * math.sin(t * 5.2 + .6)
        y1 = H * (.86 - .02 * t) + 38 * math.sin(t * 4.4 + 1.9)
        boven.append((x, y0)); onder.append((x, y1))
    md.polygon(boven + onder[::-1], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2))
    stof = Image.new('RGBA', (W, H), (238, 233, 222, 255))
    plooi = Image.new('L', (W, H), 128); pd = ImageDraw.Draw(plooi)
    for x in range(W):
        v = 128 + 34 * math.sin(x / W * 9.5 + 1.2) + 16 * math.sin(x / W * 23)
        pd.line((x, 0, x, H), fill=int(v))
    plooi = plooi.rotate(-14, resample=Image.BICUBIC, expand=False).filter(ImageFilter.GaussianBlur(18))
    sch = Image.new('RGBA', (W, H), (90, 80, 70, 0)); sch.putalpha(plooi.point(lambda v: max(0, 128 - v) * 2))
    gl = Image.new('RGBA', (W, H), WIT + (0,)); gl.putalpha(plooi.point(lambda v: max(0, v - 128) * 2))
    stof.alpha_composite(sch); stof.alpha_composite(gl)
    lg = ingekleurd(A('logo.png'), (20, 84, 176), breedte=int(W * .95)).rotate(-8, resample=Image.BICUBIC, expand=True)
    lg.putalpha(lg.getchannel('A').point(lambda v: v * 80 // 100))
    stof.alpha_composite(lg, (int(W * .05), int(H * .40)))
    stof.putalpha(m)
    s_ = Image.new('RGBA', (W, H), (0, 20, 50, 0)); s_.putalpha(m.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 6 // 10))
    img.alpha_composite(s_, (0, 10))
    img.alpha_composite(stof)
    return img


def _selectiekaart(w, h, naam, uitsnede):
    """Liggende spelerskaart: blauwe gloed, achternaam als handtekening, speler van hoofd tot middel."""
    k = Image.new('RGBA', (w, h), (2, 12, 40, 255))
    gloed = Image.new('L', (w, h), 0)
    ImageDraw.Draw(gloed).ellipse((-w * .15, h * .15, w * .85, h * 1.45), fill=255)
    gloed = gloed.filter(ImageFilter.GaussianBlur(w * .14))
    blauw = Image.new('RGBA', (w, h), (22, 104, 240, 255)); blauw.putalpha(gloed)
    k.alpha_composite(blauw)
    streep = Image.new('L', (w, h), 0)
    ImageDraw.Draw(streep).polygon([(w * .55, 0), (w * .72, 0), (w * .38, h), (w * .2, h)], fill=60)
    wl = Image.new('RGBA', (w, h), (120, 180, 255, 0)); wl.putalpha(streep.filter(ImageFilter.GaussianBlur(w * .05)))
    k.alpha_composite(wl)
    # handtekening: achternaam in handschrift, wit en half doorzichtig, achter de speler
    _, achter = _naamlabel(naam)
    sig = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0))
    fs = font('sign', h * .62)
    txt = achter.capitalize() if len(naam.split()) > 1 else naam
    ImageDraw.Draw(sig).text((w, h), txt, font=fs, fill=WIT + (150,), anchor='mm')
    sig = sig.rotate(12, resample=Image.BICUBIC).crop(sig.getbbox() or (0, 0, 1, 1))
    s2 = min(w * 1.12 / sig.width, h * .66 / sig.height, 1.8)
    sig = sig.resize((max(1, int(sig.width * s2)), max(1, int(sig.height * s2))), Image.LANCZOS)
    k.alpha_composite(sig, ((w - sig.width) // 2, int(h * .22)))
    if not uitsnede:                                # speler zelf wordt in het raster getekend (hoofd steekt uit)
        d = ImageDraw.Draw(k); c = WIT + (60,)
        d.ellipse((w * .40, h * .14, w * .60, h * .50), fill=c)
        d.rounded_rectangle((w * .26, h * .55, w * .74, h * 1.2), radius=int(w * .12), fill=c)
    return k


def wedstrijdselectie_carrousel(spelers, per_pagina=8, **kw):
    """Selectie over meerdere slides (Instagram-carrousel): standaard 8 spelers per slide in 2 kolommen, grotere
    kaarten. Geeft een lijst beelden; elke slide krijgt de titel en 'n/m'."""
    rijen = sorted(spelers, key=lambda r: (not str(r[0]).isdigit(), int(r[0]) if str(r[0]).isdigit() else 0))[:16]
    delen = [rijen[i:i + per_pagina] for i in range(0, len(rijen), per_pagina)] or [[]]
    return [wedstrijdselectie(d, pagina=(i + 1, len(delen)) if len(delen) > 1 else None, kolommen=2 if per_pagina <= 8 else 4, **kw)
            for i, d in enumerate(delen)]


def wedstrijdselectie(spelers, titel='Wedstrijd selectie HS1', sponsorlogo=None, sponsorlabel='Wedstrijdsponsor',
                      competitielogo=None, formaat=(1080, 1350), aanvoerder=None, pagina=None, kolommen=4):
    """Wedstrijdselectie zoals het oude HS1-beeld: titel in blokletters met 3D-rand, liggende spelerskaarten
    (rugnummer in een zwart vak linksboven, achternaam rechtsonder, handtekening erachter) op blauwe stof met
    een golvende Hellas-vlag. spelers: [(nummer, 'Volledige naam', uitsnede_png_of_None)], max. 16, op nummer.
    4:5 met marges die ook in het 3:4-profielraster van Instagram passen; onderin ruimte voor de sponsor."""
    W, H = formaat
    img = _vlag_achtergrond(W, H)
    # titel: letters in Squada One, cijfers in Teko (1 met vlag), blauwe 3D-rand naar rechtsonder
    t = titel.upper(); px = 104
    def stukken(px):
        uit = []
        for ch in t:
            f = _teko(px * 1.06) if ch.isdigit() else font('squada', px)
            uit.append((ch, f))
        return uit
    def breedte(px):
        d = ImageDraw.Draw(Image.new('L', (1, 1)))
        return sum(d.textlength(ch, font=f) for ch, f in stukken(px)) + .02 * px * (len(t) - 1)
    while breedte(px) > W - 100 and px > 40:
        px -= 2
    laag = Image.new('RGBA', (W, 200), (0, 0, 0, 0))
    def schrijf(dx, dy, kleur):
        x = (W - breedte(px)) / 2 + dx; dd = ImageDraw.Draw(laag)
        for ch, f in stukken(px):
            dd.text((x, 150 + dy), ch, font=f, fill=kleur, anchor='ls'); x += dd.textlength(ch, font=f) + .02 * px
    for n_ in range(7, 0, -1):
        schrijf(n_ * .6, n_ * .6, (12, 74, 170, 255))
    schrijf(0, 0, WIT + (255,))
    sch = Image.new('RGBA', laag.size, (0, 0, 0, 0)); sch.putalpha(laag.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v: v * 7 // 10))
    img.alpha_composite(sch, (4, 18)); img.alpha_composite(laag, (0, 0))
    # raster
    rijen = sorted(spelers, key=lambda r: (not str(r[0]).isdigit(), int(r[0]) if str(r[0]).isdigit() else 0))[:16]
    kol = kolommen; mx = 44 if kol == 4 else 70; gx = 26 if kol == 4 else 44
    cw = int((W - 2 * mx - (kol - 1) * gx) / kol); ch = int(cw * .70)
    n_r = max(1, -(-len(rijen) // kol))
    onder = 210 if sponsorlogo else 90
    top = 196
    if kol == 2:                                     # carrousel: kaarten zo groot als de hoogte toelaat
        ch = int(min(ch, (H - top - onder - 40 - (n_r - 1) * 44) / n_r)); cw = int(ch / .70)
        mx = (W - kol * cw - gx) // 2
    gy = int(min(70 if kol == 4 else 48, (H - top - onder - n_r * ch) / max(n_r - 1, 1))) if n_r > 1 else 0
    y0 = top + (H - top - onder - (n_r * ch + (n_r - 1) * gy)) / 2
    zwart = (12, 12, 14, 255)
    for i, (nr, naam, uit) in enumerate(rijen):
        r, c = divmod(i, kol)
        in_rij = min(kol, len(rijen) - r * kol)
        xs = (W - (in_rij * cw + (in_rij - 1) * gx)) / 2
        x = int(xs + c * (cw + gx)); y = int(y0 + r * (ch + gy))
        s_ = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(s_).rectangle((x + 4, y + 8, x + cw + 4, y + ch + 8), fill=(0, 10, 30, 150))
        img.alpha_composite(s_.filter(ImageFilter.GaussianBlur(7)))
        img.alpha_composite(_selectiekaart(cw, ch, naam, uit), (x, y))
        if uit:                                     # speler: hoofd steekt boven de kaart uit, onderkant afgesneden
            p_ = Image.open(uit).convert('RGBA')
            bb = p_.getchannel('A').getbbox() or (0, 0, p_.width, p_.height)
            p_ = p_.crop(bb)
            s3 = (cw * .62) / p_.width
            p_ = p_.resize((round(p_.width * s3), round(p_.height * s3)), Image.LANCZOS)
            boven = int(ch * .16)                   # zoveel steekt het hoofd uit
            p_ = p_.crop((0, 0, p_.width, ch + boven))
            sp_ = Image.new('RGBA', img.size, (0, 0, 0, 0))
            sp_.alpha_composite(p_, (x + (cw - p_.width) // 2, y - boven))
            sch2 = Image.new('RGBA', img.size, (0, 10, 30, 0)); sch2.putalpha(sp_.getchannel('A').filter(ImageFilter.GaussianBlur(6)).point(lambda v: v * 5 // 10))
            img.alpha_composite(sch2, (3, 4)); img.alpha_composite(sp_)
        d = ImageDraw.Draw(img)
        if str(nr).strip():                          # rugnummer: zwart vak linksboven, steekt iets uit
            fn = font('din', ch * .36); tw = d.textlength(str(nr), font=fn)
            bw = int(max(ch * .30, tw + ch * .12)); bh = int(ch * .30)
            d.rectangle((x - 6, y - 4, x - 6 + bw, y - 4 + bh), fill=zwart)
            d.text((x - 6 + bw / 2, y - 4 + bh / 2 + 1), str(nr), font=fn, fill=WIT, anchor='mm')
        if aanvoerder is not None and (str(aanvoerder) == str(nr) or str(aanvoerder).lower() == naam.lower()):
            r_ = int(ch * .13); cx_ = x + cw - r_ - 8; cy_ = y + r_ + 8      # aanvoerder: C rechtsboven
            d.ellipse((cx_ - r_ - 3, cy_ - r_ - 3, cx_ + r_ + 3, cy_ + r_ + 3), fill=zwart)
            d.ellipse((cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_), fill=(255, 205, 40, 255))
            d.text((cx_, cy_ + 1), 'C', font=font('din', r_ * 1.5), fill=zwart, anchor='mm')
        klein, groot = _naamlabel(naam)              # naam: zwart vak rechtsonder, steekt iets uit
        schaal = 1.0                                 # lange achternaam: lettergrootte omlaag tot het label op de kaart past
        while True:
            fg = font('din', ch * .155 * schaal); fk = font('din6', ch * .13 * schaal)
            sp = ch * .155 * schaal * .1
            wg = sum(d.textlength(c_, font=fg) for c_ in groot) + sp * (len(groot) - 1)
            wk = d.textlength(klein, font=fk) if klein else 0
            if wk + wg + ch * .16 <= cw + 6 or schaal < .55: break
            schaal -= .04
        lw = int(wk + wg + ch * .16); lh = int(ch * .20)
        bx1 = x + cw + 6; by1 = y + ch + 5
        d.rectangle((bx1 - lw, by1 - lh, bx1, by1), fill=zwart)
        tx = bx1 - lw + ch * .08; ty = by1 - lh / 2 + 1
        if klein:
            d.text((tx, ty), klein.strip(), font=fk, fill=WIT, anchor='lm'); tx += wk + ch * .02
        for c_ in groot:
            d.text((tx, ty), c_, font=fg, fill=WIT, anchor='lm'); tx += d.textlength(c_, font=fg) + sp
    # onderkant: wedstrijdsponsor in het midden, competitielogo rechts
    if sponsorlogo:
        band = Image.new('RGBA', (W, onder + 40), NACHTBLAUW + (0,))
        verloop(band, [(0, NACHTBLAUW, 0), (.3, NACHTBLAUW, 210), (1, (0, 30, 62), 245)])
        img.alpha_composite(band, (0, H - onder - 40))
        _label(img, (W / 2, H - onder + 70), sponsorlabel, 24, ZAALLIJN, lijnen=90)
        lg = _wit_logo(sponsorlogo, 420, 84)
        img.alpha_composite(lg, (int((W - lg.width) / 2), H - onder + 92 + (84 - lg.height) // 2))
    if pagina:                                       # carrousel: n/m rechtsboven
        tekst(img, (W - 44, 44), f'{pagina[0]}/{pagina[1]}', 'label', 22, WIT, .08, anker='rm')
    sch_ = Image.open(competitielogo or A('competitie-schild.png')).convert('RGBA')
    sch_ = sch_.resize((70, int(sch_.height * 70 / sch_.width)), Image.LANCZOS)
    img.alpha_composite(sch_, (W - 44 - 70, H - 40 - sch_.height))
    return klaar(img)


def _uitkomstpil(img, cx, y, uitkomst, px=26):
    """Pil WINST (groen) / VERLIES (rood) / GELIJK (grijs), kleuren als bij de weekenduitslagen."""
    t, kleur, ink = {'W': ('WINST', WINST, WIT), 'V': ('VERLIES', VERLIES, WIT), 'G': ('GELIJK', ZAALLIJN, NACHTBLAUW)}[uitkomst]
    w = breedte_van(t, 'din', px, .12) + px * 1.4; h = px * 1.45
    ImageDraw.Draw(img).rounded_rectangle((cx - w / 2, y, cx + w / 2, y + h), radius=int(h / 2), fill=kleur + (255,))
    _ruw(img, (cx, y + h * .72), t, 'din', px, ink, .12, anker='ms')


def _scoreregel(img, cx, y, links, rechts, hellas_links=True, px=140):
    """'31 – 27' met zachte schaduw; de Hellas-score wit, de tegenstander lichtblauw."""
    wa = breedte_van(links, 'din5', px, .02); wd = breedte_van('–', 'din5', px * .7); gap = px * .14
    x0 = cx - (wa + gap + wd + gap + breedte_van(rechts, 'din5', px, .02)) / 2
    ka, kb = (WIT, ZAALLIJN) if hellas_links else (ZAALLIJN, WIT)
    sch = Image.new('RGBA', img.size, (0, 0, 0, 0))
    for laag, schaduw in ((sch, True), (img, False)):
        x = x0
        _ruw(laag, (x, y), links, 'din5', px, NACHTBLAUW if schaduw else ka, .02, anker='ls'); x += wa + gap
        _ruw(laag, (x, y - px * .1), '–', 'din5', px * .7, NACHTBLAUW if schaduw else WIT, anker='ls'); x += wd + gap
        _ruw(laag, (x, y), rechts, 'din5', px, NACHTBLAUW if schaduw else kb, .02, anker='ls')
        if schaduw:
            img.alpha_composite(sch.filter(ImageFilter.GaussianBlur(8)))


def fulltime_matchday(foto, score_hellas, score_tegenstander, tegenstander_logo, thuis=True, soort='competitie',
                      competitie='Next Handball League', seizoen='2026/27', speelronde=None, ronde=None, kopregel=None,
                      uitsnede='auto', focus=(.5, .3), kopkleur=None, sponsorlogo=None, sponsorlabel='Wedstrijdsponsor'):
    """Full-time in de stijl van next match / matchday (1080x1080): kop FULL-TIME (speler ervoor), wedstrijdregel
    met 'Eindstand', de uitslag tussen de clubtegels met een pil WINST/GELIJK/VERLIES, optioneel de wedstrijdsponsor
    groot onderin (zoals matchday-sponsorstijl 'skyline'). Thuisploeg links."""
    is_beker = soort == 'beker' or 'beker' in (competitie or '').lower()
    if not kopregel:
        delen = [competitie if is_beker else f'{competitie} {seizoen}'.strip()]
        if is_beker and ronde:
            delen.append(ronde)
        elif speelronde:
            delen.append(f'Speelronde {speelronde}')
        delen.append('Eindstand')
        kopregel = ' / '.join(d for d in delen if d)
    img = matchday_huidig(foto, tegenstander_logo, thuis=thuis, soort=soort, competitie=competitie, kop='FULL-TIME',
                          kopregel=kopregel, uitsnede=uitsnede, focus=focus, kopkleur=kopkleur,
                          sponsorlogo=sponsorlogo, sponsorlabel=sponsorlabel, sponsorstijl='skyline',
                          tegels=False).convert('RGBA')
    W, H = img.size
    y = 690 if sponsorlogo else 760
    if sponsorlogo:                                 # sponsorblok heeft al een eigen overloop over de skyline
        over = Image.new('RGBA', (W, 330), NACHTBLAUW + (0,))
        verloop(over, [(0, NACHTBLAUW, 0), (.5, NACHTBLAUW, 170), (1, NACHTBLAUW, 200)])
        img.alpha_composite(over, (0, y - 130))
    else:                                           # waas loopt door tot onderin, skyline er weer bovenop
        over = Image.new('RGBA', (W, H - (y - 130)), NACHTBLAUW + (0,))
        verloop(over, [(0, NACHTBLAUW, 0), (.4, NACHTBLAUW, 170), (1, NACHTBLAUW, 215)])
        img.alpha_composite(over, (0, y - 130))
        sk = Image.open(A('skyline-huidig.png')).convert('RGBA')
        img.alpha_composite(sk, (0, H - sk.height))
    t = 128
    links, rechts = ('hellas', tegenstander_logo) if thuis else (tegenstander_logo, 'hellas')
    img.alpha_composite(_tegel(links, t), (110, y))
    img.alpha_composite(_tegel(rechts, t), (W - 110 - t, y))
    sh, st = str(score_hellas).strip(), str(score_tegenstander).strip()
    a, b = (sh, st) if thuis else (st, sh)
    _scoreregel(img, W / 2, y + t - 8, a, b, hellas_links=thuis)
    try:
        uitkomst = 'W' if int(sh) > int(st) else 'V' if int(sh) < int(st) else 'G'
        _uitkomstpil(img, W / 2, y - 52, uitkomst)
    except ValueError:
        pass
    return klaar(img)


def fulltime_huidig(foto, score_hellas, score_tegenstander, tegenstander_logo, thuis=True, hashtag='#HVHELLAS', hellas_eerst=None):
    """Huidige full-time-post (1080x1350). thuis=False: de tegenstander staat bovenaan (thuisploeg eerst)."""
    if hellas_eerst is None:
        hellas_eerst = thuis
    W, H = 1080, 1350
    img = foto_vullend(foto, W, H, (.55, .3))
    verloop(img, [(0, (255, 255, 255), 70), (1, (255, 255, 255), 70)])
    _anna_verloop(img, .82)
    # FULL-TIME schuin, met omlijnde echo erachter
    for dx, dy, omlijn, a in ((-105, 60, 4, 230), (0, 0, 0, 255)):
        laag = Image.new('RGBA', (1300, 330), (0, 0, 0, 0))
        _ruw(laag, (40, 270), 'FULL-TIME', 'anton', 205, WIT, anker='ls', omlijning=omlijn, alpha=a)
        laag = laag.transform(laag.size, Image.AFFINE, (1, .18, -48, 0, 1, 0), Image.BICUBIC)
        img.alpha_composite(laag, (int(170 + dx), int(0 + dy)))
    rijen = [('hellas', score_hellas), (tegenstander_logo, score_tegenstander)]
    if not hellas_eerst:
        rijen.reverse()
    for i, (lg, sc) in enumerate(rijen):
        y = 675 + i * 280
        ImageDraw.Draw(img).rectangle((118, y, 370, y + 232), fill=(236, 238, 255, 225))
        laag = Image.new('RGBA', img.size, (0, 0, 0, 0))
        _ruw(laag, (212, y + 172), str(sc), 'anton', 158, SCOREBLAUW, .1, anker='ms')
        laag = laag.transform(laag.size, Image.AFFINE, (1, .12, -.12 * (y + 120), 0, 1, 0), Image.BICUBIC)
        img.alpha_composite(laag)
        img.alpha_composite(_tegel(lg, 148), (337, y + 46))
    _ruw(img, (W - 63, H - 70), hashtag, 'pop7', 37, WIT, .01, anker='rs')
    return klaar(img)


DAGEN = {'MA': 'MAANDAG', 'DI': 'DINSDAG', 'WO': 'WOENSDAG', 'DO': 'DONDERDAG', 'VR': 'VRIJDAG', 'ZA': 'ZATERDAG', 'ZO': 'ZONDAG'}


def kopregel_maken(soort='competitie', competitie='Next Handball League', seizoen='2026/27', speelronde=None,
                   ronde=None, hal='Hellas Hal', dag='ZATERDAG', tijd='19:00'):
    """Bouwt de kopregel van de matchday, zoals de club hem nu schrijft:
    competitie: 'NEXT HANDBALL LEAGUE 2026/27 / SPEELRONDE 4 / HELLAS HAL/ ZATERDAG 19:00'
    beker:      'BEKER / KWARTFINALE / SPORTHAL BOSWIJK / DONDERDAG 21:10'"""
    dag = DAGEN.get(dag.upper()[:2], dag.upper()) if dag else ''
    delen = []
    if soort in ('beker', 'bekerwedstrijd'):
        delen.append(competitie if competitie and 'beker' in competitie.lower() else 'Beker')
        if ronde:
            delen.append(ronde)
    else:
        delen.append(f'{competitie} {seizoen}'.strip())
        if speelronde:
            delen.append(f'Speelronde {speelronde}')
        if ronde:
            delen.append(ronde)
    regel = ' / '.join(delen) + f' / {hal}/ {dag} {tijd}'
    return regel.upper()


def _grijs(im, w):
    import numpy as np
    s = w / im.width
    g = im.convert('L').resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    return np.asarray(g, dtype=np.float64) / 255.0, s


def _zoek(I, T, M):
    """Plek (x, y) waar sjabloon T (met masker M) het best in beeld I past: gemaskeerde SSD via FFT."""
    import numpy as np
    H, W = I.shape; h, w = T.shape
    if h > H or w > W:
        return None, float('inf')
    sh = (H + h, W + w)
    F = lambda a: np.fft.rfft2(a, sh)
    corr = lambda a, k: np.fft.irfft2(F(a) * np.conj(F(k)), sh)[:H - h + 1, :W - w + 1]
    n = M.sum()
    if n < 50:
        return None, float('inf')
    ssd = corr(I * I, M) - 2 * corr(I, M * T) + (M * T * T).sum()
    y, x = np.unravel_index(np.argmin(ssd), ssd.shape)
    return (int(x), int(y)), float(ssd[y, x] / n)


def uitsnede_uitlijnen(foto, uitsnede):
    """Maakt van een uitgeknipte speler (PNG met transparantie, elk formaat: strak bijgesneden, groter of kleiner)
    een masker op exact de pixels van de originele foto. Geeft een RGBA-beeld op het formaat van de foto terug:
    de foto zelf, met alleen de speler zichtbaar. Werkt ook met een uitsnede die door beeldgeneratie is gemaakt,
    omdat alleen de vorm (het masker) wordt gebruikt."""
    import numpy as np
    P = ImageOps.exif_transpose(Image.open(foto)).convert('RGB') if isinstance(foto, str) else foto.convert('RGB')
    C = Image.open(uitsnede).convert('RGBA') if isinstance(uitsnede, str) else uitsnede.convert('RGBA')
    bb = C.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    if not bb:
        raise ValueError('De uitsnede is helemaal transparant.')
    if C.size == P.size:
        x, y, s = 0, 0, 1.0
    elif abs(C.width / C.height - P.width / P.height) < .01 and bb != (0, 0, C.width, C.height):
        x, y, s = 0, 0, P.width / C.width          # hele foto, alleen een andere resolutie
    else:
        C = C.crop(bb)
        I, f = _grijs(P, 360)                       # grof zoeken over schalen
        best = (float('inf'), None, None)
        for s in np.geomspace(.25, 4, 49):
            tw = C.width * s * f
            if tw < 12 or tw > I.shape[1] or C.height * s * f > I.shape[0]:
                continue
            Cs = C.resize((max(1, round(C.width * s * f)), max(1, round(C.height * s * f))), Image.LANCZOS)
            T = np.asarray(Cs.convert('L'), dtype=np.float64) / 255.0
            M = (np.asarray(Cs.getchannel('A'), dtype=np.float64) > 128).astype(np.float64)
            pos, sc = _zoek(I, T, M)
            if pos and sc < best[0]:
                best = (sc, s, (pos[0] / f, pos[1] / f))
        if best[1] is None:
            raise ValueError('Kon de uitsnede niet in de foto terugvinden. Is het dezelfde foto?')
        s, (x, y) = best[1], best[2]
        I, f = _grijs(P, 900)                       # schaal verfijnen op hogere resolutie
        best = (float('inf'), s, (x, y))
        for s2 in s * np.geomspace(.95, 1.05, 21):
            Cs = C.resize((max(1, round(C.width * s2 * f)), max(1, round(C.height * s2 * f))), Image.LANCZOS)
            if Cs.width > I.shape[1] or Cs.height > I.shape[0]:
                continue
            T = np.asarray(Cs.convert('L'), dtype=np.float64) / 255.0
            M = (np.asarray(Cs.getchannel('A'), dtype=np.float64) > 128).astype(np.float64)
            pos, sc = _zoek(I, T, M)
            if pos and sc < best[0]:
                best = (sc, s2, (pos[0] / f, pos[1] / f))
        s, (x, y) = best[1], best[2]
        # fijn zoeken rond de grove plek, op ware grootte (beperkt venster)
        Cs = C.resize((round(C.width * s), round(C.height * s)), Image.LANCZOS)
        m = 12
        x0, y0 = max(0, int(x) - m), max(0, int(y) - m)
        x1, y1 = min(P.width, int(x) + Cs.width + m), min(P.height, int(y) + Cs.height + m)
        I2 = np.asarray(P.crop((x0, y0, x1, y1)).convert('L'), dtype=np.float64) / 255.0
        T2 = np.asarray(Cs.convert('L'), dtype=np.float64) / 255.0
        M2 = (np.asarray(Cs.getchannel('A'), dtype=np.float64) > 128).astype(np.float64)
        pos, _ = _zoek(I2, T2[:I2.shape[0], :I2.shape[1]], M2[:I2.shape[0], :I2.shape[1]])
        if pos:
            x, y = x0 + pos[0], y0 + pos[1]
        C, s = Cs, 1.0
    alpha = Image.new('L', P.size, 0)
    a = C.getchannel('A')
    if s != 1.0:
        a = a.resize((round(C.width * s), round(C.height * s)), Image.LANCZOS)
    alpha.paste(a, (int(round(x)), int(round(y))))
    uit = P.convert('RGBA'); uit.putalpha(alpha)
    return uit


_NET = None


def _saillant(im):
    """Masker (0..1) van het opvallendste onderwerp met U2-Net-p (Apache-2.0, via rembg), draait met OpenCV."""
    import numpy as np, cv2
    global _NET
    if _NET is None:
        _NET = cv2.dnn.readNetFromONNX(A('u2netp.onnx'))
    a = np.asarray(im.convert('RGB').resize((320, 320), Image.LANCZOS), dtype=np.float32) / 255.0
    a = a / max(float(a.max()), 1e-6)
    a = (a - np.array([.485, .456, .406], np.float32)) / np.array([.229, .224, .225], np.float32)
    _NET.setInput(a.transpose(2, 0, 1)[None].astype(np.float32))
    namen = list(_NET.getUnconnectedOutLayersNames())
    m = (_NET.forward('1959') if '1959' in namen else _NET.forward())[0, 0]   # '1959' = d0, het eindmasker
    m = (m - m.min()) / (m.max() - m.min() + 1e-8)
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, Image.LANCZOS), dtype=np.float32) / 255.0


def uitsnede_maken(foto, keuze='hellas'):
    """Knipt de speler automatisch uit (geen beeldgeneratie: alleen een masker, de pixels blijven de foto).
    keuze: 'hellas' = de speler in wit/blauw (Hellas-tenue), 'grootste' = het grootste onderwerp, 'alle' = alles.
    Geeft een RGBA-beeld op het formaat van de foto terug, klaar voor matchday_huidig(uitsnede=...)."""
    import numpy as np, cv2
    P = ImageOps.exif_transpose(Image.open(foto)).convert('RGB') if isinstance(foto, str) else foto.convert('RGB')
    m = _saillant(P)
    if keuze != 'alle':
        n, lab, st, _ = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8), 8)
        if n > 1:
            groot = st[1:, cv2.CC_STAT_AREA].max()
            kand = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= .2 * groot]
            if keuze == 'hellas' and len(kand) > 1:
                hsv = cv2.cvtColor(np.asarray(P), cv2.COLOR_RGB2HSV)
                wit = (hsv[..., 1] < 60) & (hsv[..., 2] > 170)
                blauw = (hsv[..., 0] >= 98) & (hsv[..., 0] <= 125) & (hsv[..., 1] > 90) & (hsv[..., 2] > 60)
                score = lambda i: ((wit | blauw) & (lab == i)).sum() / max(1, (lab == i).sum())
                kies = max(kand, key=score)
            else:
                kies = max(kand, key=lambda i: st[i, cv2.CC_STAT_AREA])
            zone = cv2.dilate((lab == kies).astype(np.uint8), np.ones((15, 15), np.uint8), iterations=2).astype(np.float32)
            m = m * zone
            # tweede, scherpere ronde rond de gekozen speler
            x, y, w, h = st[kies, :4]
            px, py = int(w * .12) + 8, int(h * .12) + 8
            x0, y0, x1, y1 = max(0, x - px), max(0, y - py), min(P.width, x + w + px), min(P.height, y + h + py)
            m2 = _saillant(P.crop((x0, y0, x1, y1)))
            fijn = np.zeros_like(m); fijn[y0:y1, x0:x1] = m2
            m = np.minimum(fijn, zone) * (m > .05)
    alfa = np.clip((m - .12) / .76, 0, 1)
    uit = P.convert('RGBA'); uit.putalpha(Image.fromarray((alfa * 255).astype(np.uint8)))
    return uit


def matchday_huidig(foto, tegenstander_logo, thuis=True, soort='competitie', competitie='Next Handball League',
                    seizoen='2026/27', speelronde=None, ronde=None, hal=None, dag='ZATERDAG', tijd='19:00',
                    kopregel=None, uitsnede='auto', focus=(.5, .3), competitielogo=None, kop=None,
                    kopkleur=None, sponsorlogo=None, sponsorlabel='Wedstrijdsponsor', sponsorstijl='rij',
                    tegels=True):
    """Huidige matchday-post (1080x1080), precies zoals nu op @hvhellas.
    thuis: True = Hellas speelt thuis (Hellas-tegel links, standaard Hellas Hal), False = uit.
    soort: 'competitie', 'beker' of 'derby' (derby = kop DERBYTIME; zet dan ook competitie/ronde goed).
    competitie: 'Next Handball League', 'Tweede divisie', 'Hoofdklasse', 'Eredivisie dames', ...
    speelronde: nummer (competitie). ronde: bijv. 'Kwartfinale' (beker).
    kopregel: alleen invullen om de automatisch gemaakte regel te overschrijven.
    kop: andere kop dan MATCHDAY/DERBYTIME, bijv. 'NEXT MATCH' (breder: past in dezelfde breedte, onder uitgelijnd).
    kopkleur: kleur van de grote kop (standaard zaallijnblauw), bijv. NACHTBLAUW; werkt het best met de spelers
    uitgeknipt vóór de kop (uitsnede), zodat de letters alleen tegen de achtergrond staan.
    sponsorlogo: wedstrijdsponsor in de rij van de clubtegels: tegels naar links, rechts een witte kaart met het
    logo en het label erboven (standaard 'Wedstrijdsponsor').
    sponsorstijl: 'rij' (tegels + kaart), 'midden' (sponsor groot tussen de clubs), 'onder' (clubs boven, grote
    kaart eronder), 'balk' (donkerblauwe balk onderin met wit logo), 'pil' (clubs naast een donkerblauwe pil),
    'skyline' (wit logo groot op een donkere overloop over de skyline).
    uitsnede: 'auto' (standaard) = de kit knipt de Hellas-speler zelf uit en zet hem vóór de kop.
    Of een eigen PNG zonder achtergrond (elk formaat); None = geen speler vóór de kop."""
    if hal is None:
        hal = 'Hellas Hal' if thuis else 'uit'
    is_beker = soort == 'beker' or 'beker' in (competitie or '').lower()
    kopregel = kopregel or kopregel_maken('beker' if is_beker else 'competitie', competitie, seizoen,
                                          speelronde, ronde, hal, dag, tijd)
    kop_tekst = kop or ('DERBYTIME' if soort == 'derby' else 'MATCHDAY')
    W = H = 1080
    img = foto_vullend(foto, W, H, focus)
    kop_img = Image.new('RGBA', (5200, 460), (0, 0, 0, 0))
    _ruw(kop_img, (0, 400), kop_tekst, 'din5', 560, kopkleur or ZAALLIJN, .02, anker='ls')
    kop_img = kop_img.crop(kop_img.getbbox())
    if kop_tekst in ('MATCHDAY', 'DERBYTIME'):      # zoals de club hem maakt: vast vlak van 700 x 307
        kop_img = kop_img.resize((700, 307), Image.LANCZOS)
    else:                                           # langere kop: zelfde letters als MATCHDAY, smaller als hij niet past
        ref = Image.new('RGBA', (3200, 460), (0, 0, 0, 0))
        _ruw(ref, (0, 400), 'MATCHDAY', 'din5', 560, ZAALLIJN, .02, anker='ls')
        rb = ref.getbbox(); sx, sy = 700 / (rb[2] - rb[0]), 307 / (rb[3] - rb[1])
        w_ = min(round(kop_img.width * sx), W - 80)
        kop_img = kop_img.resize((w_, round(kop_img.height * sy)), Image.LANCZOS)
    img.alpha_composite(kop_img, ((W - kop_img.width) // 2 if kop_img.width > 700 else 186, 68))
    if uitsnede == 'auto':                         # zelf uitknippen; lukt dat niet, dan zonder uitsnede
        try:
            uitsnede = uitsnede_maken(foto)
        except Exception as e:
            print('Automatisch uitknippen lukte niet:', e); uitsnede = None
    if uitsnede is not None:                       # speler vóór de kop; elk formaat uitsnede wordt uitgelijnd
        los = uitsnede if (not isinstance(uitsnede, str) and uitsnede.size == Image.open(foto).size) else uitsnede_uitlijnen(foto, uitsnede)
        s = max(W / los.width, H / los.height)
        los = los.resize((math.ceil(los.width * s), math.ceil(los.height * s)), Image.LANCZOS)
        x = int((los.width - W) * focus[0]); y = int((los.height - H) * focus[1])
        img.alpha_composite(los.crop((x, y, x + W, y + H)))
    sch = Image.open(competitielogo or A('competitie-schild.png')).convert('RGBA')   # bovenbalk altijd bovenop
    sch = sch.resize((82, int(sch.height * 82 / sch.width)), Image.LANCZOS)
    img.alpha_composite(sch, (20, 17))
    _ruw(img, (115, 52), kopregel.upper(), 'din', passend(kopregel.upper(), 'din', 34, 780), WIT, .03, anker='lm')
    _ruw(img, (W - 17, 29), '#HVHELLAS', 'din', 31, WIT, .04, anker='rm')
    links, rechts = ('hellas', tegenstander_logo) if thuis else (tegenstander_logo, 'hellas')
    if sponsorlogo and sponsorstijl != 'rij':
        pass                                       # getekend na de skyline (_sponsorblok)
    elif sponsorlogo:                              # zelfde rij: twee clubtegels + sponsorkaart, samen gecentreerd
        x0 = (W - (148 + 54 + 148 + 54 + 300)) // 2
        img.alpha_composite(_tegel(links, 148), (x0, 738))
        img.alpha_composite(_tegel(rechts, 148), (x0 + 202, 738))
        _sponsorkaart(img, (x0 + 404, 738, x0 + 704, 886), sponsorlogo, .14)
        lab = sponsorlabel.upper()
        sch = Image.new('RGBA', img.size, (0, 0, 0, 0))
        _ruw(sch, (x0 + 554, 722), lab, 'din', 26, NACHTBLAUW, .08, anker='ms')
        img.alpha_composite(sch.filter(ImageFilter.GaussianBlur(4)))
        _ruw(img, (x0 + 554, 722), lab, 'din', 26, WIT, .08, anker='ms')
    elif tegels:
        img.alpha_composite(_tegel(links, 148), (392, 738))
        img.alpha_composite(_tegel(rechts, 148), (594, 738))
    sk = Image.open(A('skyline-huidig.png')).convert('RGBA')      # de skyline uit de huidige posts
    img.alpha_composite(sk, (0, H - sk.height))
    if sponsorlogo and sponsorstijl != 'rij':
        _sponsorblok(img, sponsorstijl, links, rechts, sponsorlogo, sponsorlabel, tegels)
    return klaar(img)


def _wit_logo(pad, breedte, hoogte):
    """Sponsorlogo als witte vorm, zo groot mogelijk binnen breedte x hoogte."""
    sl = Image.open(pad).convert('RGBA'); bb = sl.getbbox(); sl = sl.crop(bb) if bb else sl
    w = Image.new('RGBA', sl.size, WIT + (255,)); w.putalpha(sl.getchannel('A'))
    s = min(breedte / w.width, hoogte / w.height)
    return w.resize((max(1, round(w.width * s)), max(1, round(w.height * s))), Image.LANCZOS)


def _label(img, xy, tekst_, px=26, kleur=WIT, lijnen=0):
    """Klein label (hoofdletters, gespatieerd) met zachte schaduw; lijnen: lengte van de streepjes ernaast."""
    x, y = xy; lab = tekst_.upper()
    sch = Image.new('RGBA', img.size, (0, 0, 0, 0))
    _ruw(sch, (x, y), lab, 'din', px, NACHTBLAUW, .12, anker='ms')
    img.alpha_composite(sch.filter(ImageFilter.GaussianBlur(4)))
    _ruw(img, (x, y), lab, 'din', px, kleur, .12, anker='ms')
    if lijnen:
        lw = breedte_van(lab, 'din', px, .12)
        d = ImageDraw.Draw(img)
        for x0, x1 in ((x - lw / 2 - 20 - lijnen, x - lw / 2 - 20), (x + lw / 2 + 20, x + lw / 2 + 20 + lijnen)):
            d.line((x0, y - px * .35, x1, y - px * .35), fill=kleur + (210,), width=2)


SKYLINE_LICHT = (70, 140, 210)                     # skyline op de donkere sponsor-overloop
SKYLINE_MENG = .45                                  # 0 = originele kleuren, 1 = egaal SKYLINE_LICHT


def _sponsorblok(img, stijl, links, rechts, sponsorlogo, label, tegels=True):
    """Varianten voor een prominente wedstrijdsponsor in de matchday-template (1080x1080)."""
    W, H = img.size
    d = ImageDraw.Draw(img)
    if stijl == 'midden':                           # [club] [grote sponsorkaart] [club]
        t, cw, gap = 148, 440, 26
        x0 = (W - (t + gap + cw + gap + t)) // 2; y = 742
        img.alpha_composite(_tegel(links, t), (x0, y))
        _sponsorkaart(img, (x0 + t + gap, y, x0 + t + gap + cw, y + t), sponsorlogo, .13)
        img.alpha_composite(_tegel(rechts, t), (x0 + t + gap + cw + gap, y))
        _label(img, (W / 2, y - 18), label, 28, lijnen=90)
    elif stijl == 'onder':                          # clubs klein boven, grote kaart eronder
        t = 112; y = 618
        img.alpha_composite(_tegel(links, t), (W // 2 - 40 - t, y))
        img.alpha_composite(_tegel(rechts, t), (W // 2 + 40, y))
        _ruw(img, (W / 2, y + t / 2 + 12), 'VS', 'din5', 38, WIT, .04, anker='ms')
        _label(img, (W / 2, 800), label, 28, lijnen=110)
        _sponsorkaart(img, (W / 2 - 300, 822, W / 2 + 300, 1000), sponsorlogo, .12)
    elif stijl == 'balk':                           # clubs boven een donkerblauwe sponsorbalk
        t = 140; y = 676
        img.alpha_composite(_tegel(links, t), (W // 2 - 14 - t, y))
        img.alpha_composite(_tegel(rechts, t), (W // 2 + 14, y))
        balk = Image.new('RGBA', (W, H - 850), NACHTBLAUW + (0,))
        verloop(balk, [(0, NACHTBLAUW, 0), (.16, NACHTBLAUW, 245), (1, (0, 36, 70), 255)])
        img.alpha_composite(balk, (0, 850))
        d.line((W * .3, 878, W * .7, 878), fill=ZAALLIJN + (120,), width=2)
        _label(img, (W / 2, 925), label, 28, ZAALLIJN, lijnen=110)
        lg = _wit_logo(sponsorlogo, 520, 110)
        img.alpha_composite(lg, ((W - lg.width) // 2, 948 + (110 - lg.height) // 2))
    elif stijl == 'pil':                            # [club] [donkerblauwe pil met label + wit logo] [club]
        t, pw, gap = 136, 470, 22; y = 748
        x0 = (W - (t + gap + pw + gap + t)) // 2
        img.alpha_composite(_tegel(links, t), (x0, y))
        px0 = x0 + t + gap
        sch = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sch).rounded_rectangle((px0, y + 6, px0 + pw, y + t + 6), radius=t // 2, fill=(0, 0, 0, 120))
        img.alpha_composite(sch.filter(ImageFilter.GaussianBlur(10)))
        d.rounded_rectangle((px0, y, px0 + pw, y + t), radius=t // 2, fill=NACHTBLAUW + (255,), outline=ZAALLIJN + (255,), width=3)
        _ruw(img, (px0 + pw / 2, y + 38), label.upper(), 'din', 22, ZAALLIJN, .12, anker='ms')
        lg = _wit_logo(sponsorlogo, pw - 120, 70)
        img.alpha_composite(lg, (int(px0 + (pw - lg.width) / 2), int(y + 50 + (70 - lg.height) / 2)))
        img.alpha_composite(_tegel(rechts, t), (px0 + pw + gap, y))
    elif stijl == 'skyline':                        # clubs zoals altijd, groot wit logo op een donkere overloop
        t = 148; y = 662
        if tegels:
            img.alpha_composite(_tegel(links, t), (392, y))
            img.alpha_composite(_tegel(rechts, t), (594, y))
        over = Image.new('RGBA', (W, H - 760), NACHTBLAUW + (0,))
        verloop(over, [(0, NACHTBLAUW, 0), (.5, NACHTBLAUW, 190), (1, NACHTBLAUW, 235)])
        img.alpha_composite(over, (0, 760))
        sk = Image.open(A('skyline-huidig.png')).convert('RGBA')       # de echte skyline, lichter gemaakt
        kleur = Image.new('RGBA', sk.size, SKYLINE_LICHT + (255,))
        licht = Image.blend(sk, kleur, SKYLINE_MENG); licht.putalpha(sk.getchannel('A'))
        img.alpha_composite(licht, (0, H - sk.height))
        _label(img, (W / 2, 900), label, 28, lijnen=120)
        lg = _wit_logo(sponsorlogo, 600, 130)
        img.alpha_composite(lg, ((W - lg.width) // 2, 922 + (130 - lg.height) // 2))


def _icoon(img, soort, cx, cy, r, kleur=WIT):
    d = ImageDraw.Draw(img); w = max(3, int(r * .16)); k = kleur + (255,)
    if soort == 'facebook':
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=k)
        _ruw(img, (cx + r * .12, cy + r * .12), 'f', 'pop8', r * 1.45, (16, 90, 165), anker='mm')
    elif soort == 'instagram':
        d.rounded_rectangle((cx - r, cy - r, cx + r, cy + r), radius=r * .32, outline=k, width=w)
        d.ellipse((cx - r * .45, cy - r * .45, cx + r * .45, cy + r * .45), outline=k, width=w)
        d.ellipse((cx + r * .5, cy - r * .7, cx + r * .7, cy - r * .5), fill=k)
    elif soort == 'telefoon':
        d.rounded_rectangle((cx - r * .58, cy - r, cx + r * .58, cy + r), radius=r * .2, outline=k, width=w)
        d.line((cx - r * .2, cy + r * .68, cx + r * .2, cy + r * .68), fill=k, width=w)
    elif soort == 'whatsapp':
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=k, width=w)
        d.polygon([(cx - r * .75, cy + r * .45), (cx - r * 1.05, cy + r * 1.05), (cx - r * .35, cy + r * .82)], fill=k)
        d.arc((cx - r * .45, cy - r * .45, cx + r * .45, cy + r * .45), 110, 250, fill=k, width=w)
    elif soort == 'mail':
        d.rectangle((cx - r, cy - r * .7, cx + r, cy + r * .7), outline=k, width=w)
        d.line((cx - r, cy - r * .7, cx, cy + r * .1, cx + r, cy - r * .7), fill=k, width=w)
    elif soort == 'web':
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=k, width=w)
        d.ellipse((cx - r * .45, cy - r, cx + r * .45, cy + r), outline=k, width=w)
        d.line((cx - r, cy, cx + r, cy), fill=k, width=w)
        d.line((cx - r * .87, cy - r * .5, cx + r * .87, cy - r * .5), fill=k, width=w)
        d.line((cx - r * .87, cy + r * .5, cx + r * .87, cy + r * .5), fill=k, width=w)


def sponsor_huidig(foto, sponsorlogo, instagram='', telefoon='', email='', website='', hashtag='#HVHELLAS'):
    """Huidige 'Sponsor of the week' (1920x1080). Laat een contactregel leeg om hem weg te laten."""
    W, H = 1920, 1080
    img = foto_vullend(foto, W, H, (.5, .35))
    verloop(img, [(0, (12, 84, 160), 222), (1, (22, 104, 178), 205)], 'h')
    for i, r in enumerate(['SPONSOR OF', 'THE WEEK']):
        _ruw(img, (192, 525 + i * 128), r, 'pop8', 118, (0, 20, 60), anker='ls', alpha=90)
        _ruw(img, (186, 519 + i * 128), r, 'pop8', 118, WIT, anker='ls')
    d = ImageDraw.Draw(img)
    d.ellipse((1362, 81, 1662, 381), fill=WIT + (255,))
    sl = Image.open(sponsorlogo).convert('RGBA'); sl.thumbnail((215, 215), Image.LANCZOS)
    img.alpha_composite(sl, (1512 - sl.width // 2, 231 - sl.height // 2))
    y = 525
    for soort, tx in (('facebook', instagram), ('whatsapp', telefoon), ('mail', email), ('web', website)):
        if tx:
            _icoon(img, soort, 1224, y, 30)
            _ruw(img, (1300, y), tx.upper(), 'pop6', 30, WIT, .02, anker='lm')
            y += 128
    _ruw(img, (66, H - 90), hashtag, 'pop7', 39, WIT, anker='ls')
    return klaar(img)


# ------------------------------------------------------------------ suggestie-versies van dezelfde vier
def fulltime(foto, score_hellas, score_tegenstander, tegenstander, tegenstander_logo=None, team='HS1', datum='',
             hellas_eerst=True, credit='Foto: IMV fotografie', focus=(.55, .3)):
    """Suggestie full-time (1080x1350): foto, Saira-koppen, scoretegels in Hellasblauw."""
    W, H = 1080, 1350; u = W / 100
    img = foto_vullend(foto, W, H, focus)
    verloop(img, [(0, SIGNAALBLAUW, 235), (.45, HELLASBLAUW, 150), (1, NACHTBLAUW, 60)], 'h')
    verloop(img, [(0, NACHTBLAUW, 150), (.25, NACHTBLAUW, 0), (.75, NACHTBLAUW, 0), (1, NACHTBLAUW, 220)])
    bovenbalk(img)
    tekst(img, (5 * u, 36 * u), 'Full-time', 'kop', 23 * u, WIT, anker='ls')
    tekst(img, (5 * u, 41 * u), f'{team} · {datum}' if datum else team, 'label', 2.4 * u, ZAALLIJN, .14, anker='ls')
    rijen = [('hellas', score_hellas, 'Hellas'), (tegenstander_logo, score_tegenstander, tegenstander)]
    if not hellas_eerst:
        rijen.reverse()
    for i, (lg, sc, nm) in enumerate(rijen):
        y = 55 * u + i * 23 * u
        vak = Image.new('RGBA', (int(40 * u), int(20 * u)), (255, 255, 255, 240))
        img.alpha_composite(vak, (int(5 * u), int(y)))
        tekst(img, (25 * u, y + 17.5 * u), str(sc), 'kop', 19 * u, HELLASBLAUW if lg == 'hellas' else NACHTBLAUW, anker='ms')
        if lg:
            img.alpha_composite(_tegel(lg, 20 * u, HELLASBLAUW), (int(45 * u), int(y)))
        tekst(img, (67 * u, y + 11.5 * u), nm, 'label', 2.4 * u, WIT, .08, anker='lm')
    if credit:
        fotocredit(img, credit)
    return klaar(img)


def sponsor(foto, sponsorlogo, naam, regel='', instagram='', telefoon='', email='', website=''):
    """Suggestie 'Partner van de week' (1920x1080 en werkt ook als LinkedIn-beeld)."""
    W, H = 1920, 1080; u = W / 100
    img = foto_vullend(foto, W, H, (.5, .35))
    verloop(img, [(0, NACHTBLAUW, 245), (.55, HELLASBLAUW, 215), (1, HELLASBLAUW, 190)], 'h')
    bovenbalk(img, tag=None)
    tekst(img, (5 * u, 30 * u), 'Partner van de week', 'label', 1.5 * u, ZAALLIJN, .14, anker='ls')
    y = 31 * u
    for r in omloop(naam, 'kop', 9 * u, 48 * u):
        y += 9 * u * .88; tekst(img, (5 * u, y), r, 'kop', 9 * u, WIT, anker='ls')
    if regel:
        alinea(img, 5 * u, y + 2.5 * u, regel, 'tekst', 1.7 * u, 44 * u, (235, 241, 248), 1.4)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((60 * u, 7 * u, 95 * u, 30 * u), radius=.8 * u, fill=WIT + (255,))
    sl = Image.open(sponsorlogo).convert('RGBA'); sl.thumbnail((int(29 * u), int(19 * u)), Image.LANCZOS)
    img.alpha_composite(sl, (int(77.5 * u - sl.width / 2), int(18.5 * u - sl.height / 2)))
    y = 35.5 * u
    for soort, tx in (('facebook', instagram), ('whatsapp', telefoon), ('mail', email), ('web', website)):
        if tx:
            _icoon(img, soort, 61.2 * u, y, 1.4 * u)
            tekst(img, (64 * u, y), tx, 'label', 1.3 * u, WIT, .06, anker='lm')
            lijn(img, 60 * u, y + 3 * u, 95 * u, dekking=.25, dikte=2)
            y += 5 * u
    tekst(img, (95 * u, H - 3 * u), '#HVHELLAS', 'label', 1.3 * u, ZAALLIJN, .08, anker='rs')
    return klaar(img)


def _foto_toon(foto, w, h, focus=(.5, .35), sterkte=.32):
    """Foto als rustige blauwe duotone: sfeer op de achtergrond, zonder dat de spelers de aandacht trekken."""
    f = foto_vullend(foto, w, h, focus).convert('L')
    f = ImageOps.autocontrast(f, cutoff=2).filter(ImageFilter.GaussianBlur(2))
    f = ImageOps.colorize(f, NACHTBLAUW, (120, 175, 230)).convert('RGBA')
    f.putalpha(int(255 * sterkte))
    return f


def _rand_weg(sl, drempel=24):
    """Snijdt een effen rand (wit of een andere kleur, ook zonder transparantie) rond een logo weg."""
    import numpy as np
    a = np.asarray(sl.convert('RGBA')).astype(np.int16)
    h, w = a.shape[:2]
    if h < 4 or w < 4:
        return sl
    hoeken = np.concatenate([a[:2, :2].reshape(-1, 4), a[:2, -2:].reshape(-1, 4), a[-2:, :2].reshape(-1, 4), a[-2:, -2:].reshape(-1, 4)])
    if np.ptp(hoeken[:, :3], axis=0).max() > drempel:          # hoeken niet effen: niets wegsnijden
        return sl
    bg = hoeken[:, :3].mean(axis=0)
    inhoud = (np.abs(a[..., :3] - bg).max(axis=2) > drempel) & (a[..., 3] > 16)
    ys, xs = np.nonzero(inhoud)
    if len(xs) == 0:
        return sl
    m = max(2, int(max(xs.max() - xs.min(), ys.max() - ys.min()) * .02))
    return sl.crop((max(0, xs.min() - m), max(0, ys.min() - m), min(w, xs.max() + 1 + m), min(h, ys.max() + 1 + m)))


def _sponsorkaart(img, box, sponsorlogo, marge=.16):
    """Witte kaart met zachte schaduw en het sponsorlogo zo groot mogelijk erin."""
    x0, y0, x1, y1 = [int(v) for v in box]; r = int((x1 - x0) * .025)
    sch = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sch).rounded_rectangle((x0, y0 + r, x1, y1 + r), radius=r, fill=NACHTBLAUW + (140,))
    img.alpha_composite(sch.filter(ImageFilter.GaussianBlur(r * 1.4)))
    ImageDraw.Draw(img).rounded_rectangle((x0, y0, x1, y1), radius=r, fill=WIT + (255,))
    sl = Image.open(sponsorlogo).convert('RGBA')
    bb = sl.getbbox()
    if bb:
        sl = sl.crop(bb)
    sl = _rand_weg(sl)
    mw, mh = (x1 - x0) * (1 - 2 * marge), (y1 - y0) * (1 - 2 * marge)
    s = min(mw / sl.width, mh / sl.height)
    sl = sl.resize((max(1, int(sl.width * s)), max(1, int(sl.height * s))), Image.LANCZOS)
    img.alpha_composite(sl, ((x0 + x1) // 2 - sl.width // 2, (y0 + y1) // 2 - sl.height // 2))


def _contact(instagram, facebook, telefoon, email, website, whatsapp=''):
    return [(s, t) for s, t in (('instagram', instagram), ('facebook', facebook), ('telefoon', telefoon),
                                ('whatsapp', whatsapp), ('mail', email), ('web', website)) if t][:4]


def sponsor_van_de_week(foto, sponsorlogo, naam, regel='Dank voor de steun aan Hellas. Samen maken we Haags handbal mogelijk.',
                        instagram='', facebook='', telefoon='', email='', website='', credit='', focus=(.5, .35), whatsapp='',
                        kop=('Sponsor', 'of the week')):
    """kop: ('Sponsor', 'of the week') of ('Nieuwe', 'sponsor'); eerste woord wit, tweede in zaallijnblauw.
    Sponsor of the week, 1080x1350 (4:5) voor Instagram. De sponsor staat centraal: groot logo op een witte kaart.
    De foto is alleen sfeer (blauwe duotone). Foto mag ook weg: foto=None. Maximaal vier contactregels."""
    W, H = 1080, 1350; u = W / 100
    img = canvas(W, H, HELLASBLAUW)
    if foto:
        img.alpha_composite(_foto_toon(foto, W, int(80 * u), focus), (0, 0))
    verloop(img, [(0, NACHTBLAUW, 150), (.14, NACHTBLAUW, 0), (.40, HELLASBLAUW, 0), (.62, HELLASBLAUW, 255), (1, HELLASBLAUW, 255)])
    zaallijnen(img, dekking=.10)
    sk = Image.open(A('skyline-huidig.png')).convert('RGBA')      # de tweekleurige skyline uit de huidige posts
    img.alpha_composite(sk, (0, H - sk.height))
    bovenbalk(img)
    k1, k2 = kop
    px = passend(f'{k1} {k2}', 'kop', 9 * u, 88 * u)
    w1 = breedte_van(f'{k1} ', 'kop', px); w2 = breedte_van(k2, 'kop', px)
    x0 = W / 2 - (w1 + w2) / 2                    # eerste deel wit, tweede zaallijn, samen gecentreerd
    tekst(img, (x0, 27.5 * u), k1, 'kop', px, WIT, anker='ls')
    tekst(img, (x0 + w1, 27.5 * u), k2, 'kop', px, ZAALLIJN, anker='ls')
    _sponsorkaart(img, (8 * u, 32 * u, 92 * u, 68 * u), sponsorlogo, .12)
    y = 74.5 * u; pxn = passend(naam, 'kop', 7.4 * u, 88 * u, minimum=int(5.2 * u))
    for r in omloop(naam, 'kop', pxn, 88 * u)[:2]:
        y += pxn * .9; tekst(img, (W / 2, y), r, 'kop', pxn, WIT, anker='ms')
    if regel:
        y = alinea(img, W / 2, y + 2 * u, regel, 'tekst', 2.6 * u, 88 * u, (235, 241, 248), 1.38, anker='ma')
    rijen = _contact(instagram, facebook, telefoon, email, website, whatsapp)
    y0 = max(y + 3.6 * u, 94 * u)
    lijn(img, 6 * u, y0 - 2.6 * u, W - 6 * u, dekking=.35, dikte=2)
    for i, (s, t) in enumerate(rijen):
        cx = 6 * u + (i % 2) * 46 * u; cy = y0 + (i // 2) * 5.6 * u + 1.2 * u
        pxc = passend(t, 'label', 1.9 * u, 38 * u, .02, minimum=int(1.3 * u))
        if len(rijen) == 1:                       # één regel: gecentreerd
            cx = W / 2 - (4.4 * u + breedte_van(t, 'label', pxc, .02)) / 2
        _icoon(img, s, cx + 1.5 * u, cy, 1.5 * u)
        tekst(img, (cx + 4.4 * u, cy), t, 'label', pxc, WIT, .02, anker='lm', hoofdletters=False)
    if credit and foto:
        fotocredit(img, credit)
    return klaar(img)


def sponsor_van_de_week_breed(foto, sponsorlogo, naam, regel='Dank voor de steun aan Hellas. Samen maken we Haags handbal mogelijk.',
                              instagram='', facebook='', telefoon='', email='', website='', credit='', focus=(.5, .35), whatsapp='',
                              kop=('Sponsor', 'of the week')):
    """Sponsor of the week (of kop=('Nieuwe', 'sponsor')), 1920x1080 (16:9) voor LinkedIn en Facebook. Tekst links, rechts het logo groot op een witte kaart.
    De foto is alleen sfeer (blauwe duotone) achter de kaart. Foto mag ook weg: foto=None."""
    W, H = 1920, 1080
    img = canvas(W, H, HELLASBLAUW)
    fx = 760
    if foto:
        img.alpha_composite(_foto_toon(foto, W - fx, H, focus), (fx, 0))
    verloop(img, [(0, HELLASBLAUW, 255), (.40, HELLASBLAUW, 255), (.62, HELLASBLAUW, 0), (1, HELLASBLAUW, 0)], 'h')
    verloop(img, [(0, NACHTBLAUW, 120), (.18, NACHTBLAUW, 0), (.7, NACHTBLAUW, 0), (1, NACHTBLAUW, 110)])
    zaallijnen(img, dekking=.07, breedte=1500)
    sk = Image.open(A('skyline-huidig.png')).convert('RGBA')
    img.alpha_composite(sk, (W - sk.width, H - sk.height))
    logo(img, 96, 84, 300)
    tekst(img, (W - 96, 132), '#HVHELLAS', 'label', 30, ZAALLIJN, .08, anker='rm')
    _sponsorkaart(img, (930, 230, 1780, 760), sponsorlogo, .12)
    x, mb = 96, 690
    tekst(img, (x, 395), kop[0], 'kop', passend(kop[0], 'kop', 150, mb), WIT, anker='ls')
    tekst(img, (x, 500), kop[1], 'kop', passend(kop[1], 'kop', 112, mb), ZAALLIJN, anker='ls')
    y = 545; px = passend(naam, 'kop', 92, mb, minimum=64)
    for r in omloop(naam, 'kop', px, mb)[:2]:
        y += px * .9; tekst(img, (x, y), r, 'kop', px, WIT, anker='ls')
    if regel:
        y = alinea(img, x, y + 26, regel, 'tekst', 34, mb, (235, 241, 248), 1.38)
    rijen = _contact(instagram, facebook, telefoon, email, website, whatsapp)
    stap = 54 if len(rijen) > 3 else 60
    y0 = max(y + 82, H - 96 - (len(rijen) - 1) * stap)
    lijn(img, x, y0 - 44, x + mb, dekking=.35, dikte=2)
    for i, (s, t) in enumerate(rijen):            # één kolom, zodat alle regels even groot blijven
        cy = y0 + i * stap
        _icoon(img, s, x + 16, cy, 16)
        pxc = passend(t, 'label', 22, mb - 50, .04, minimum=15)
        tekst(img, (x + 50, cy), t, 'label', pxc, WIT, .04, anker='lm', hoofdletters=False)
    if credit and foto:
        fotocredit(img, credit)
    return klaar(img)


# ================================================================== themaweken
# Het themabeeld (scene) maakt ChatGPT met beeldgeneratie. De kit zet er de feiten exact op:
# de infobalk onderin, de clublogo's en eventueel de spelerslijst. Zo kloppen namen, datum en logo's altijd.
_FONTS.update({'bc4': 'BarlowCondensed-Regular.ttf', 'bc5': 'BarlowCondensed-Medium.ttf', 'bc6': 'BarlowCondensed-SemiBold.ttf'})
MAANDEN = ['JANUARI', 'FEBRUARI', 'MAART', 'APRIL', 'MEI', 'JUNI', 'JULI', 'AUGUSTUS', 'SEPTEMBER', 'OKTOBER', 'NOVEMBER', 'DECEMBER']


def _ico(img, soort, cx, cy, r, kleur=WIT):
    d = ImageDraw.Draw(img); w = max(3, int(r * .14)); k = kleur + (255,)
    if soort == 'competitie':      # schildje
        d.line([(cx - r * .8, cy - r * .75), (cx, cy - r * 1.0), (cx + r * .8, cy - r * .75), (cx + r * .8, cy),
                (cx, cy + r), (cx - r * .8, cy), (cx - r * .8, cy - r * .75)], fill=k, width=w, joint='curve')
    elif soort == 'datum':         # kalender
        d.rounded_rectangle((cx - r, cy - r * .8, cx + r, cy + r), radius=r * .15, outline=k, width=w)
        d.line((cx - r, cy - r * .35, cx + r, cy - r * .35), fill=k, width=w)
        for i in (-.5, .5):
            d.line((cx + i * r, cy - r * 1.05, cx + i * r, cy - r * .6), fill=k, width=w)
        for gx in (-.5, 0, .5):
            for gy in (.1, .55):
                d.rectangle((cx + gx * r - r * .1, cy + gy * r - r * .1, cx + gx * r + r * .1, cy + gy * r + r * .1), fill=k)
    elif soort == 'tijd':
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=k, width=w)
        d.line((cx, cy, cx, cy - r * .6), fill=k, width=w); d.line((cx, cy, cx + r * .45, cy + r * .2), fill=k, width=w)
    elif soort == 'hal':           # locatiespeld
        d.ellipse((cx - r * .75, cy - r, cx + r * .75, cy + r * .5), fill=k)
        d.polygon([(cx - r * .62, cy - r * .05), (cx, cy + r * 1.05), (cx + r * .62, cy - r * .05)], fill=k)
        d.ellipse((cx - r * .28, cy - r * .5, cx + r * .28, cy + r * .06), fill=(0, 0, 0, 0))


def datum_tekst(dag, datum):
    """('ZA', '3-10') of ('zaterdag', '3 oktober') -> 'ZATERDAG 3 OKTOBER'"""
    dag = DAGEN.get(dag.upper()[:2], dag.upper())
    if '-' in datum:
        d_, m_ = datum.split('-')[:2]
        datum = f'{int(d_)} {MAANDEN[int(m_) - 1]}'
    return f'{dag} {datum.upper()}'


def infobalk(img, competitie, speelronde, dag, datum, tijd, hal, accent=(90, 160, 255), ronde=None):
    """Vaste infobalk onderin (zoals in de themaposts): competitie + speelronde | datum + tijd | hal."""
    W, H = img.size; u = W / 100
    bh = 11 * u
    laag = Image.new('RGBA', (W, int(bh)), (0, 0, 0, 0))
    verloop(laag, [(0, (4, 10, 24), 0), (.25, (4, 10, 24), 215), (1, (4, 10, 24), 240)])
    img.alpha_composite(laag, (0, int(H - bh)))
    d = ImageDraw.Draw(img)
    y0 = H - bh + 1.6 * u
    d.line((5 * u, y0, W - 5 * u, y0), fill=accent + (200,), width=max(2, int(.2 * u)))
    cy = H - bh / 2 + 1 * u
    kolommen = [('competitie', competitie.upper(), f'SPEELRONDE {speelronde}' if speelronde else (ronde or '').upper()),
                ('datum', datum_tekst(dag, datum), tijd),
                ('hal', hal.upper(), '')]
    bw = (W - 10 * u) / 3
    for i, (ico, a, b) in enumerate(kolommen):
        x = 5 * u + i * bw
        _ico(img, ico, x + 3.2 * u, cy, 1.9 * u)
        tx = x + 7 * u
        if b:
            _ruw(img, (tx, cy - .3 * u), a, 'bc4', passend(a, 'bc4', 2.9 * u, bw - 9 * u), WIT, .01, anker='ls')
            _ruw(img, (tx, cy + 2.9 * u), b, 'bc6', 3.1 * u, WIT, .01, anker='ls')
        else:
            _ruw(img, (tx, cy + 1.2 * u), a, 'bc6', passend(a, 'bc6', 3.4 * u, bw - 9 * u), WIT, .01, anker='ls')
        if i < 2:
            d.line((x + bw - 1 * u, cy - 3 * u, x + bw - 1 * u, cy + 3 * u), fill=WIT + (150,), width=max(2, int(.15 * u)))
    return img


def logo_duo(img, tegenstander_logo, thuis=True, y=None, breedte=None):
    """Thuisploeg links, uitploeg rechts, met een dun streepje ertussen (zoals in de themaposts)."""
    W, H = img.size; u = W / 100
    breedte = breedte or 30 * u
    y = int(y if y is not None else 26 * u)
    hel = ingekleurd(A('logo.png'), WIT, breedte=breedte)
    teg = Image.open(tegenstander_logo).convert('RGBA'); teg.thumbnail((int(breedte * .7), int(hel.height * 1.6)), Image.LANCZOS)
    links, rechts = (hel, teg) if thuis else (teg, hel)
    h = max(links.height, rechts.height)
    laag = Image.new('RGBA', img.size, (0, 0, 0, 0))
    laag.alpha_composite(links, (int(W / 2 - 3 * u - links.width), int(y + (h - links.height) / 2)))
    laag.alpha_composite(rechts, (int(W / 2 + 3 * u), int(y + (h - rechts.height) / 2)))
    ImageDraw.Draw(laag).line((W / 2, y - 1 * u, W / 2, y + h + 1 * u), fill=WIT + (230,), width=max(2, int(.25 * u)))
    schaduw = Image.new('RGBA', img.size, (0, 0, 0, 0))     # zachte schaduw: leesbaar op elke scène
    schaduw.putalpha(laag.getchannel('A').filter(ImageFilter.GaussianBlur(1.6 * u)).point(lambda v: int(min(255, v * 1.6) * .75)))
    img.alpha_composite(schaduw)
    img.alpha_composite(laag)
    return img


def spelers_blok(img, spelers, accent=(90, 160, 255), titel=('PLAYERS', 'READY')):
    """Spelerslijst in twee kolommen boven de infobalk (zoals 'Players ready')."""
    W, H = img.size; u = W / 100
    top = H - 43 * u
    laag = Image.new('RGBA', (W, int(43 * u)), (0, 0, 0, 0))
    verloop(laag, [(0, (4, 10, 24), 0), (.15, (4, 10, 24), 200), (1, (4, 10, 24), 235)])
    img.alpha_composite(laag, (0, int(top)))
    _ruw(img, (5 * u, top + 15 * u), titel[0], 'anton', 11 * u, (245, 236, 214), anker='ls')
    _ruw(img, (5 * u, top + 25 * u), titel[1], 'anton', 11 * u, accent, anker='ls')
    _ruw(img, (5 * u, top + 29.5 * u), 'HV HELLAS DEN HAAG', 'bc5', 2.3 * u, WIT, .35, anker='ls')
    half = (len(spelers) + 1) // 2
    for k, kolom in enumerate((spelers[:half], spelers[half:])):
        x = 42 * u + k * 30 * u
        for i, (nr, naam) in enumerate(kolom):
            y = top + 7 * u + i * (22 * u / max(half, 1)) * 1.08
            _ruw(img, (x, y), str(nr), 'bc6', 3.2 * u, accent, anker='ls')
            _ruw(img, (x + 5 * u, y), naam.upper(), 'bc5', passend(naam.upper(), 'bc5', 3.2 * u, 23 * u), WIT, anker='ls')
    d = ImageDraw.Draw(img)
    d.line((40 * u, top + 3 * u, 40 * u, top + 31 * u), fill=accent + (160,), width=max(2, int(.15 * u)))
    return img


def thema_afwerking(scene, soort, tegenstander_logo, thuis, competitie, speelronde, dag, datum, tijd, hal,
                    spelers=None, logos=True, formaat=(1080, 1350), accent=(90, 160, 255), ronde=None):
    """Maakt van een themabeeld een complete post.
    soort: 'next' (next match), 'matchday' of 'players' (matchday met spelerslijst).
    logos=False als de clublogo's al goed in het themabeeld staan."""
    W, H = formaat; u = W / 100
    img = foto_vullend(scene, W, H, (.5, .4))
    if logos:
        logo_duo(img, tegenstander_logo, thuis, y=(28 if soort != 'players' else 26) * u)
    if soort == 'players' and spelers:
        spelers_blok(img, spelers, accent)
    infobalk(img, competitie, speelronde, dag, datum, tijd, hal, accent, ronde)
    return klaar(img)
