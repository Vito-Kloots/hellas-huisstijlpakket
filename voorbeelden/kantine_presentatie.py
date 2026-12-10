"""Voorbeeld: presentatie voor de kantine-tv over de wedstrijdsponsor (1920x1080), zoals FM Group bij HS1 – Humby Bevo HS2 (28 nov 2026).
8 dia's: spotlight, wie ze zijn, in cijfers, wat ze doen, de wedstrijd, de wedstrijdselectie (optioneel), contact, bedankt.
Teksten haal je van de eigen website van de sponsor (home, over ons, contact) en pas je per sponsor aan.
Zet in bron/: foto.jpg (IMV-actiefoto), sponsorlogo.png, tegenstander.png. Optioneel bron/selectie/: selectie.json
([[rugnummer, "naam", true/false], ...]) + per speler <rugnummer>.png (uitgeknipt).
Draai:  python voorbeelden/kantine_presentatie.py   -> posts/kantine/ (dia's, video .mp4 met 10 s per dia, .pdf, overzicht.jpg)"""
import sys, os, json, glob, subprocess
H_ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H_, '..', 'kit')); import hellas_posts as k
from PIL import Image, ImageDraw, ImageFilter
B = os.path.join(H_, '..', 'bron'); UIT = os.path.join(H_, '..', 'posts', 'kantine')
LOGO_PAD = f'{B}/sponsorlogo.png'
LOGO = Image.open(LOGO_PAD).convert('RGBA')
BEVO = f'{B}/tegenstander.png'
FOTO = f'{B}/foto.jpg'
W, H = 1920, 1080
ROOD, NB, ZL, WIT = (161, 21, 41), k.NACHTBLAUW, k.ZAALLIJN, k.WIT      # ROOD = de kleur van de sponsor (streepjes)
TEGEN = 'HUMBY BEVO HS2'
DATUM = 'ZATERDAG 28 NOVEMBER  ·  19:00  ·  HELLAS HAL'
SEL = f'{B}/selectie'

def basis(foto=False, sterkte=1.0):
    if foto:
        img = k.foto_vullend(FOTO, W, H, (.6, .25)).convert('RGBA')
        ov = Image.new('RGBA', (W, H), NB + (0,))
        k.verloop(ov, [(0, NB, int(150 * sterkte)), (.55, NB, int(215 * sterkte)), (1, NB, 245)], 'h')
        img.alpha_composite(ov)
    else:
        img = Image.new('RGBA', (W, H), NB + (255,))
        k.verloop(img, [(0, (0, 52, 100), 255), (1, (0, 30, 60), 255)])
        k.zaallijnen(img, dekking=.10)
    sk = Image.open(k.A('skyline-huidig.png')).convert('RGBA')
    sk = sk.resize((W, int(sk.height * W / sk.width)), Image.LANCZOS)
    licht = Image.blend(sk, Image.new('RGBA', sk.size, (70, 140, 210, 255)), .45); licht.putalpha(sk.getchannel('A').point(lambda v: int(v * .55)))
    img.alpha_composite(licht, (0, H - sk.height))
    k.logo(img, 70, 46, 170)
    k._ruw(img, (W - 70, 92), 'WEDSTRIJDSPONSOR HS1', 'din', 34, ZL, .12, anker='rm')
    return img

def kaart(img, box, marge=.13, schaduw=True):
    x0, y0, x1, y1 = [int(v) for v in box]
    if schaduw:
        sch = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sch).rounded_rectangle((x0, y0 + 14, x1, y1 + 14), radius=22, fill=(0, 0, 0, 140))
        img.alpha_composite(sch.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1, y1), radius=22, fill=WIT + (255,))
    d.rectangle((x0 + 24, y1 - 9, x1 - 24, y1), fill=ROOD + (255,))
    mw, mh = (x1 - x0) * (1 - 2 * marge), (y1 - y0) * (1 - 2 * marge)
    s = min(mw / LOGO.width, mh / LOGO.height)
    lg = LOGO.resize((int(LOGO.width * s), int(LOGO.height * s)), Image.LANCZOS)
    img.alpha_composite(lg, ((x0 + x1 - lg.width) // 2, (y0 + y1 - 6 - lg.height) // 2))

def kop(img, x, y, s, px=96, kleur=WIT, anker='ls'):
    k._ruw(img, (x, y), s.upper(), 'din', px, kleur, .02, anker=anker)

def balkje(img, x, y, b=90):
    ImageDraw.Draw(img).rectangle((x, y, x + b, y + 8), fill=ROOD + (255,))

def body(img, x, y, s, px=40, maxb=900, kleur=WIT, rol='tekst'):
    return k.alinea(img, x, y, s, rol, px, maxb, kleur, 1.4)

def klein_logo(img):
    kaart(img, (W - 70 - 300, H - 70 - 150, W - 70, H - 70), .14)

slides = []

# 1 titel
img = basis(foto=True, sterkte=.9)
k._ruw(img, (W * .68, 290), 'IN DE SPOTLIGHT', 'din', 64, WIT, .06, anker='ms')
k._label(img, (W * .68, 350), 'Onze wedstrijdsponsor', 36, lijnen=120)
kaart(img, (W * .68 - 330, 385, W * .68 + 330, 700), .15)
k._ruw(img, (W * .68, 800), f'HV HELLAS HS1  –  {TEGEN}', 'din', 64, WIT, .04, anker='ms')
k._ruw(img, (W * .68, 860), DATUM, 'din5', 40, ZL, .08, anker='ms')
slides.append(img)

# 2 wie
img = basis()
balkje(img, 160, 230)
kop(img, 160, 340, 'Empowering', 110)
kop(img, 160, 450, 'floral partners.', 110, ZL)
y_ = body(img, 160, 510, "FM Group is een toonaangevend platform in de wereldwijde sierteeltsector. Het bedrijf verbindt "
          "Preferred Suppliers met bloemisten, groothandelaren en retailers over de hele wereld.", 38, 1300)
body(img, 160, y_ + 24, "Daarom zijn we blij dat FM Group deze thuiswedstrijd ondersteunt als wedstrijdsponsor.", 38, 1300, WIT, 'tekst2')
klein_logo(img)
slides.append(img)

# 3 in cijfers
img = basis()
balkje(img, 160, 230); kop(img, 160, 330, 'FM Group in cijfers', 96)
cijfers = [('2.000', 'werknemers'), ('750 mln', 'jaarlijkse omzet'), ('32.500', 'klanten'), ('5.400', 'leveranciers'), ('102', 'landen')]
cw, gap, y0 = 300, 30, 420
x0 = (W - (5 * cw + 4 * gap)) // 2
d = ImageDraw.Draw(img)
for i, (n, l) in enumerate(cijfers):
    x = x0 + i * (cw + gap)
    img.alpha_composite(Image.new('RGBA', (cw, 280), (255, 255, 255, 22)), (x, y0))
    d.rectangle((x, y0, x + cw, y0 + 8), fill=ROOD + (255,))
    k._ruw(img, (x + cw / 2, y0 + 165), n, 'din', 96, WIT, .02, anker='ms')
    k._ruw(img, (x + cw / 2, y0 + 225), l.upper(), 'din5', 32, ZL, .08, anker='ms')
k._ruw(img, (W / 2, 800), 'HOOFDKANTOOR IN DE KWAKEL  ·  VESTIGINGEN IN DUITSLAND, FRANKRIJK, DE VS EN AUSTRALIË', 'din5', 32, ZL, .08, anker='ms')
slides.append(img)

# 4 wat ze doen
img = basis()
balkje(img, 160, 230); kop(img, 160, 330, 'Wat doet FM Group?', 96)
cols = [('Wereldwijd', "Contractteelt, inkoop, verkoop en distributie van bloemen, planten en accessoires."),
        ('Verantwoordelijk', "Duurzaam ondernemen: duurzaam inkopen, fijne samenwerkingen en transparantie."),
        ('Innovatief', "Datagestuurd, met marketinginnovatie en de beste distributietechnologie.")]
cw, gap, x0, y0 = 500, 50, 160, 400
for i, (t, s) in enumerate(cols):
    x = x0 + i * (cw + gap)
    img.alpha_composite(Image.new('RGBA', (cw, 360), (255, 255, 255, 22)), (x, y0))
    d = ImageDraw.Draw(img); d.rectangle((x, y0, x + cw, y0 + 8), fill=ROOD + (255,))
    k._ruw(img, (x + 40, y0 + 90), t.upper(), 'din', 52, WIT, .03, anker='ls')
    body(img, x + 40, y0 + 130, s, 33, cw - 80, ZL)
k._ruw(img, (160, 870), 'MENSELIJK  ·  VERANTWOORDELIJK  ·  VOORUITSTREVEND', 'din5', 34, ZL, .1, anker='ls')
klein_logo(img)
slides.append(img)

# 5 de wedstrijd
img = basis(foto=True, sterkte=1.0)
k._ruw(img, (W / 2, 250), DATUM, 'din', 46, ZL, .1, anker='ms')
t = 230
img.alpha_composite(k._tegel('hellas', t), (W // 2 - 60 - t, 300))
img.alpha_composite(k._tegel(BEVO, t), (W // 2 + 60, 300))
k._ruw(img, (W / 2, 300 + t / 2 + 22), 'VS', 'din5', 64, WIT, .04, anker='ms')
k._ruw(img, (W / 2, 610), f'HV HELLAS HS1  –  {TEGEN}', 'din5', 38, WIT, .08, anker='ms')
k.tekst(img, (W / 2, 650), 'Vanavond mede mogelijk gemaakt door FM Group!', 'tekst2', 38, WIT, anker='ma')
k._label(img, (W / 2, 760), 'Wedstrijdsponsor', 34, lijnen=130)
kaart(img, (W / 2 - 230, 785, W / 2 + 230, 965), .15)
slides.append(img)

# 6 wedstrijdselectie (alleen als de selectie er is)
if os.path.exists(f'{SEL}/selectie.json'):
    SELECTIE = [(nr, naam, f'{SEL}/{nr}.png' if heeft else None) for nr, naam, heeft in json.load(open(f'{SEL}/selectie.json'))]
    wit = k._wit_logo; k._wit_logo = lambda *a: Image.new('RGBA', (1, 1), (0, 0, 0, 0))
    img = k.wedstrijdselectie(SELECTIE, titel='Wedstrijd selectie HS1', sponsorlogo=LOGO_PAD, formaat=(W, H), kolommen=6,
                              aanvoerder=json.load(open(f'{SEL}/aanvoerder.json')) if os.path.exists(f'{SEL}/aanvoerder.json') else 'Kevin Pronk').convert('RGBA')
    k._wit_logo = wit
    kaart(img, (W / 2 - 170, 950, W / 2 + 170, 1066), .12)
    slides.append(img)

# 7 contact
img = basis()
kaart(img, (160, 250, 760, 560), .15)
k.tekst(img, (160, 600), 'Empowering floral partners.', 'tekst', 36, ZL)
k._ruw(img, (160, 730), 'FMGROUP.FM', 'din', 60, WIT, .04, anker='ls')
k._ruw(img, (160, 800), 'BLOEMEN, PLANTEN EN ACCESSOIRES  ·  WERELDWIJD', 'din5', 34, ZL, .06, anker='ls')
for i, (t, a, b) in enumerate([('Hoofdkantoor', 'Betula 31', '1424 LH De Kwakel'),
                               ('Wereldwijd', 'Hannover  ·  Rezé  ·  Miami', 'Brisbane')]):
    y = 300 + i * 230
    ImageDraw.Draw(img).rectangle((1060, y - 10, 1068, y + 150), fill=ROOD + (255,))
    k._ruw(img, (1100, y + 40), t.upper(), 'din', 46, WIT, .04, anker='ls')
    k.tekst(img, (1100, y + 70), a, 'tekst', 36, ZL)
    k.tekst(img, (1100, y + 115), b, 'tekst', 36, ZL)
slides.append(img)

# 8 bedankt
img = basis(foto=True, sterkte=1.05)
kaart(img, (W / 2 - 300, 190, W / 2 + 300, 470), .15)
k._ruw(img, (W / 2, 580), 'FM GROUP,', 'din', 48, ZL, .08, anker='ms')
kop(img, W / 2, 690, 'Bedankt voor jullie', 110, anker='ms')
kop(img, W / 2, 800, 'betrokkenheid en support', 110, anker='ms')
balkje(img, W / 2 - 45, 845)
k.tekst(img, (W / 2, 900), 'Samen maken we er een mooie handbalavond van!', 'tekst2', 46, WIT, anker='ma')
slides.append(img)

os.makedirs(f'{UIT}/slides', exist_ok=True)
for f in glob.glob(f'{UIT}/slides/*.jpg'): os.remove(f)
for i, s in enumerate(slides, 1):
    s.convert('RGB').save(f'{UIT}/slides/{i:02d}.jpg', quality=93)

# video voor de tv: 10 s per dia, 1 s overvloei; plus pdf en overzicht
fs = sorted(glob.glob(f'{UIT}/slides/*.jpg')); n = len(fs)
args = ['ffmpeg', '-y', '-loglevel', 'error']
for f in fs: args += ['-loop', '1', '-t', '10', '-i', f]
s, prev = [], '0'
for i in range(1, n):
    out = f'v{i}' if i < n - 1 else 'vout'
    s.append(f'[{prev}][{i}]xfade=transition=fade:duration=1:offset={9*i}[{out}]'); prev = out
args += ['-filter_complex', ';'.join(s) + ';[vout]format=yuv420p[v]', '-map', '[v]', '-r', '30', '-c:v', 'libx264',
         '-crf', '18', '-movflags', '+faststart', f'{UIT}/kantine-presentatie.mp4']
subprocess.run(args, check=True)          # ffmpeg nodig (Mac: brew install ffmpeg)
ims = [Image.open(p).convert('RGB') for p in fs]
ims[0].save(f'{UIT}/kantine-presentatie.pdf', save_all=True, append_images=ims[1:], resolution=150)
ov = Image.new('RGB', (1940, -(-n // 2) * 560 - 20), 'white')
for i, im in enumerate(ims): ov.paste(im.resize((960, 540)), ((i % 2) * 980, (i // 2) * 560))
ov.save(f'{UIT}/overzicht.jpg', quality=85)
print('klaar:', n, "dia's in posts/kantine/")
