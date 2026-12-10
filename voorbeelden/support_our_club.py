"""SUPPORT OUR CLUB – za 12 december 2026, Hellas Hal (4:5). Schone versie in huisstijl van de AI-post van 10 dec.
Logo's van de clubsites: handbalvolendam.nl (KRAS/Volendam), handbalvenlo.nl (Fortes Venlo), hvaalsmeer.nl (HVA)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit')); import hellas_posts as k
from PIL import Image, ImageDraw
H_ = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H_, '..', 'posts'); B = os.path.join(H_, '..', 'bron')
W, H = 1080, 1350
NB, ZL, WIT = k.NACHTBLAUW, k.ZAALLIJN, k.WIT

def tegel(pad, maat, bg):
    if pad == 'hellas': return k._tegel('hellas', maat)
    lg = Image.open(pad).convert('RGBA')
    if lg.getchannel('A').getextrema()[0] == 255: return lg.resize((maat, maat), Image.LANCZOS)
    t = Image.new('RGBA', (maat, maat), bg + (255,)); lg.thumbnail((int(maat * .84), int(maat * .84)), Image.LANCZOS)
    t.alpha_composite(lg, ((maat - lg.width) // 2, (maat - lg.height) // 2)); return t

img = Image.new('RGBA', (W, H), NB + (255,))
k.verloop(img, [(0, (0, 52, 100), 255), (1, (0, 30, 60), 255)])
k.zaallijnen(img, dekking=.10)
sk = Image.open(k.A('skyline-huidig.png')).convert('RGBA'); sk = sk.resize((W, int(sk.height * W / sk.width)), Image.LANCZOS)
licht = Image.blend(sk, Image.new('RGBA', sk.size, (70, 140, 210, 255)), .45); licht.putalpha(sk.getchannel('A').point(lambda v: int(v * .5)))
img.alpha_composite(licht, (0, H - sk.height))
k.bovenbalk(img)

k._ruw(img, (W / 2, 355), 'SUPPORT', 'din5', 225, WIT, .02, anker='ms')
k._ruw(img, (W / 2, 555), 'OUR CLUB', 'din5', 225, ZL, .02, anker='ms')
k._label(img, (W / 2, 620), 'Zaterdag 12 december  ·  Hellas Hal', 30, lijnen=70)

rijen = [('17:00', 'D1', f'{B}/kras-logo3.png', (12, 22, 40), 'Tegen de ongeslagen koploper'),
         ('18:00', 'SPANDOEKEN', None, None, 'Met de jeugd, voor Heren 1'),
         ('19:00', 'HEREN 1', f'{B}/hva.png', None, None),
         ('21:00', 'DAMES 1', f'{B}/fortes-wit.webp', (12, 22, 40), None)]
y, rh, gap, x0, x1, t = 664, 130, 16, 60, W - 60, 104
d = ImageDraw.Draw(img)
for tijd, team, logo_, bg, extra in rijen:
    img.alpha_composite(Image.new('RGBA', (x1 - x0, rh), (255, 255, 255, 24)), (x0, y))
    d.rectangle((x0, y, x0 + 8, y + rh), fill=ZL + (255,))
    k._ruw(img, (x0 + 44, y + rh / 2 + 24), tijd, 'din5', 72, WIT, .02, anker='ls')
    if extra:
        k._ruw(img, (x0 + 262, y + rh / 2 - 2), team, 'din5', 60, WIT, .03, anker='ls')
        k._ruw(img, (x0 + 264, y + rh / 2 + 38), extra.upper(), 'din', 26, ZL, .08, anker='ls')
    else:
        k._ruw(img, (x0 + 262, y + rh / 2 + 22), team, 'din5', 60, WIT, .03, anker='ls')
    if logo_:
        ty = y + (rh - t) // 2
        img.alpha_composite(tegel('hellas', t, None), (x1 - 30 - 2 * t - 64, ty))
        k._ruw(img, (x1 - 30 - t - 32, ty + t / 2 + 14), 'VS', 'din5', 38, ZL, .04, anker='ms')
        img.alpha_composite(tegel(logo_, t, bg), (x1 - 30 - t, ty))
    y += rh + gap
k._ruw(img, (W / 2, H - 36), 'KOM WAT EERDER EN STEUN ONZE TEAMS!', 'din5', 40, WIT, .06, anker='ms')
img.convert('RGB').save(f'{O}/support-our-club.jpg', quality=93); print('ok')
