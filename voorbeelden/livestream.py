"""Voorbeeld: livestreambanner (YouTube-miniatuur 1280x720) voor een thuiswedstrijd, zoals Hellas – DFS Arnhem (3 dec 2026).
Per helft een eigen versie met een gouden label ('1e helft', '2e helft').
Zet in bron/: foto.jpg (IMV-actiefoto, speler rechts in beeld) en tegenstander.png.
Draai:  python voorbeelden/livestream.py   -> posts/livestream-helft1.jpg en posts/livestream-helft2.jpg
De banner zet je in YouTube Studio als miniatuur bij de livestream."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'kit')); import hellas_posts as H
from PIL import Image, ImageDraw, ImageFilter, ImageChops
B, O = os.path.join(HERE, '..', 'bron'), os.path.join(HERE, '..', 'posts')

W, Hh = 1280, 720


def thumb(foto, tegenstander, tegenstander_logo, datum, out, focus=(.5, .2), team='HS1', competitie='Next Handball League', hal='Hellas Hal', extra=None):
    img = H.canvas(W, Hh, H.NACHTBLAUW)
    fx = 520
    img.alpha_composite(H.foto_vullend(foto, W - fx, Hh, focus), (fx, 0))
    H.verloop(img, [(0, H.NACHTBLAUW, 255), (.40, H.HELLASBLAUW, 245), (.62, H.HELLASBLAUW, 60), (1, H.HELLASBLAUW, 0)], 'h')
    H.verloop(img, [(0, H.NACHTBLAUW, 120), (.2, H.NACHTBLAUW, 0), (.7, H.NACHTBLAUW, 0), (1, H.NACHTBLAUW, 200)])
    los = H.uitsnede_maken(foto)                               # speler scherp vóór het verloop, pixels van de foto
    s = max((W - fx) / los.width, Hh / los.height)
    los = los.resize((int(los.width * s) + 1, int(los.height * s) + 1), Image.LANCZOS)
    x = int((los.width - (W - fx)) * focus[0]); y = int((los.height - Hh) * focus[1])
    laag = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); laag.alpha_composite(los.crop((x, y, x + W - fx, y + Hh)), (fx, 0))
    ramp = Image.linear_gradient('L').rotate(90, expand=True).resize((220, Hh))   # links 0 -> rechts 255: zachte linkerrand
    fade = Image.new('L', (W, Hh), 255); fade.paste(Image.new('L', (fx, Hh), 0), (0, 0)); fade.paste(ramp, (fx, 0))
    laag.putalpha(ImageChops.darker(laag.getchannel('A'), fade))
    img.alpha_composite(laag)
    sk = Image.open(H.A('skyline-huidig.png')).convert('RGBA')
    sk = sk.resize((W, int(sk.height * W / sk.width)), Image.LANCZOS)
    img.alpha_composite(sk, (0, Hh - sk.height))
    # livestream-label
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((60, 58, 330, 112), radius=27, fill=(255, 255, 255, 255))
    d.ellipse((82, 74, 104, 96), fill=(226, 35, 35, 255))
    H.tekst(img, (118, 86), 'Livestream', 'label2', 25, H.NACHTBLAUW, .08, anker='lm')
    if extra:                                                   # tweede pil, bv. '1e helft'
        bw = H.breedte_van(extra, 'label2', 25, .08) + 48
        d.rounded_rectangle((346, 58, 346 + bw, 112), radius=27, fill=H.GOUD + (255,))
        H.tekst(img, (346 + bw / 2, 86), extra, 'label2', 25, H.NACHTBLAUW, .08, anker='mm')
    # teams
    H.tekst(img, (56, 250), 'Hellas', 'kop', 150, H.WIT, anker='ls')
    px = H.passend(tegenstander, 'kop', 150, 600, minimum=80)
    H.tekst(img, (56, 250 + 20 + px * .95), tegenstander, 'kop', px, H.ZAALLIJN, anker='ls')
    yb = 250 + 20 + px * .95 + 26
    # logo's
    t1 = H._tegel('hellas', 110); t2 = H._tegel(tegenstander_logo, 110)
    img.alpha_composite(t1, (60, int(yb + 6))); img.alpha_composite(t2, (184, int(yb + 6)))
    regel2 = ' · '.join(x for x in (datum, hal) if x)
    regel1 = ' · '.join(x for x in (team, competitie) if x)
    if regel1:
        H.tekst(img, (320, int(yb + (44 if regel2 else 61))), regel1, 'label2', 22, H.WIT, .06, anker='lm')
    if regel2:
        px2 = H.passend(regel2, 'label', 22, 370, .06, minimum=16)            # eindigt vóór de skyline rechts
        H.tekst(img, (320, int(yb + 80)), regel2, 'label', px2, H.ZAALLIJN, .06, anker='lm')
    H.klaar(img).save(out, quality=92)
    print(out)


if __name__ == '__main__':
    for helft in ('1e helft', '2e helft'):
        thumb(f'{B}/foto.jpg', 'DFS Arnhem', f'{B}/tegenstander.png', 'Do 3 dec · 19:30',
              f'{O}/livestream-helft{helft[0]}.jpg', focus=(.5, .2), competitie='Landelijke beker', extra=helft)
