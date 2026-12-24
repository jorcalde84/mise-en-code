"""Recipe photos.   python3 photos.py <folder of pictures>      (needs: pip install pillow)

Reads every picture in the folder, and in the folders inside it, writes two light
copies of each to photos/, and updates the MEC_PHOTOS table in index.src.html.
Then run build.mjs.

A picture finds its recipe by its name: call it like the recipe (accents and
punctuation don't matter), or by one of the shorter names below. More photos of a
dish: put 2, 3 and so on after the name. They are shown in that order, the one
without a number first.

This site and its files are public. Before adding a picture, look at who is in it.
"""
import sys, pathlib, json, hashlib, io, base64, unicodedata, re
from PIL import Image, ImageOps, ImageCms, ImageFilter

# shorter names, without number or ending: the recipe's id
WHO = {
    'reverse engineered pavlova': 'nposlv3u', 'classic roman carbonara': 'ylk9siou', 'cazuela coccion lenta': '127vfi2s',
    'bun bo xao': 'w0gjfq3j', 'creme brulee': '1cp93np5', 'pebre': 'wrglees3', 'carbonada': '8rr06994',
    'empanada pino chilena': 'w3rd5xgp', 'ragu alla bolognese': '0lbij7cm', 'torta tres leches': 'f9s6ryvp',
    'torta tres leches new': 'f9s6ryvp', 'pancitos dulces': '4zdc97sj', 'pie limon': 'oy0ijfbr', 'lomo saltado': 'ok48nd53',
    'kao pat bpuu': 'hyq0eck9', 'pad-thai': 'z77pbigj', "soupe a l'oignon": 'y9m2rhkn', 'jasmine rice': 'l7p7z3qo',
    'albondigas': 'rrfmsiyg', 'tortilla de patatas': 'e3g4sc7z', 'porotos': '6a51wbgi', 'salsa pomodoro': 'nzf7zbif',
    'pure de papas': 'wfypn81q', 'pesto': 'juykn63u', 'pollo arvejado': 'abntjdqy', 'papas al horno': 'k9guumrh',
    'salmon con sesamo y soya': 'n0eiy408', 'sopa de zapallo': 'yf14n03s', 'boeuf-bourguignon': 'a19dpv7t',
    'punta de ganso al horno': '0c6w2t94', 'guacamole': '1cr49bn2', 'asado': 'n683blll', 'ensalada griega': 'pg08pxyl',
    'cochinita-pibil': 'p2ct0fje', 'steak tartare': '6j0d1nce', 'salmorejo': 'qhdmyz04', 'chimichurri': 'chim8sce',
}
# how to frame a picture, all from 0 to 1 (a picture that isn't here is framed on its centre):
#   at     where the dish is: across, down
#   open   what to centre when the card is open, if that is something else
#   crop   use only this part: left, top, right, bottom
#   order  its place, if not the number in its name
#   None   leave this picture out
LOOK = {
    'reverse engineered pavlova': dict(at=(.5, .52)),
    'reverse engineered pavlova 2': dict(at=(.5, .55), crop=(.17, .54, .8, 1)),
    'classic roman carbonara': dict(at=(.45, .5)),
    'cazuela coccion lenta': dict(at=(.44, .47)),
    'cazuela coccion lenta 2': dict(at=(.49, .47)),
    'bun bo xao': dict(at=(.4, .55)),
    'creme brulee': dict(at=(.46, .5)),
    'creme brulee 2': dict(at=(.55, .47)),
    'pebre': dict(at=(.49, .5)),
    'carbonada': dict(at=(.5, .45)),
    'empanada pino chilena': dict(at=(.55, .5)),
    'empanada pino chilena 2': None,
    'empanada pino chilena 3': dict(at=(.48, .46)),
    'empanada pino chilena 4': dict(at=(.52, .5)),
    'ragu alla bolognese': dict(at=(.52, .46)),
    'torta tres leches': dict(at=(.52, .5)),
    'torta tres leches new': dict(at=(.5, .42), order=2),
    'torta tres leches new 2': None,
    'pancitos dulces 2': dict(at=(.49, .5), crop=(.24, .515, .76, 1)),
    'pie limon': dict(at=(.5, .47)),
    'lomo saltado': dict(at=(.5, .55), open=(.5, .42)),
    'lomo saltado 2': dict(at=(.53, .45)),
    'kao pat bpuu': dict(at=(.45, .52)),
    'pad-thai': dict(at=(.5, .52)),
    "soupe a l'oignon": dict(at=(.48, .34)),
    'jasmine rice': dict(at=(.5, .47)),
    'albondigas': dict(at=(.5, .45)),
    'tortilla de patatas': dict(at=(.52, .56)),
    'porotos': dict(at=(.55, .5)),
    'salsa pomodoro': dict(at=(.52, .46)),
    'pure de papas': dict(at=(.5, .45)),
    'pesto': dict(at=(.43, .47)),
    'pesto2': dict(at=(.45, .48), crop=(.24, .41, .8, .98)),
    'pollo arvejado': dict(at=(.5, .58)),
    'papas al horno': dict(at=(.52, .49)),
    'salmon con sesamo y soya': dict(at=(.55, .47)),
    'salmon con sesamo y soya 2': dict(at=(.47, .55), crop=(.06, .12, .8, 1)),
    'sopa de zapallo': dict(at=(.52, .5)),
    'boeuf-bourguignon': dict(at=(.5, .46)),
    'punta de ganso al horno': dict(at=(.55, .47)),
    'guacamole': dict(at=(.5, .53)),
    'asado2': dict(at=(.45, .62)),
    'asado3': dict(at=(.5, .47), crop=(.25, .36, .83, 1)),
    'ensalada griega': dict(at=(.52, .42)),
    'cochinita-pibil': dict(at=(.5, .5)),
    'steak tartare': dict(at=(.5, .42)),
    'steak tartare 2': None,
    'salmorejo': dict(at=(.5, .44), crop=(.075, 0, .83, 1)),
    'chimichurri': dict(at=(.45, .5)),
    'torta tres leches 3': None,
    'base de pino chileno': dict(at=(.42, .4)),
    'merengue italiano tradicional para reposteria de la katto': dict(at=(.48, .4)),
    'pancitos dulces de la katto': dict(at=(.5, .5), crop=(.3, .645, .78, 1), order=3),
    'salsa bolognesa adaptado de la katto sin la cajita de salsa de tomate malloa': dict(at=(.5, .48)),
    'sofrito general para cocina chilena': dict(at=(.44, .5)),
    'cola de mono de la pao': dict(at=(.55, .56)),
    'scrambled eggs': dict(at=(.55, .47)),
}
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'photos'


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFD', s.lower()).encode('ascii', 'ignore').decode()).strip('-')


def srgb(im):
    icc = im.info.get('icc_profile')
    if icc:
        try:
            return ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), outputMode='RGB')
        except Exception:
            pass
    return im.convert('RGB')


def prepare(f, look):
    """Writes the two copies of one picture and returns its line for the table."""
    raw = f.read_bytes()
    im = srgb(ImageOps.exif_transpose(Image.open(io.BytesIO(raw))))
    w, h = im.size
    crop = look.get('crop')
    if crop:
        im = im.crop((round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h)))
        w, h = im.size
    # the name carries a fingerprint of the picture, so a new picture is never confused with a saved old one
    mark = hashlib.sha1(raw + (json.dumps(crop).encode() if crop else b'')).hexdigest()[:6]
    n = f'{slug(f.stem)}-{mark}'
    for width in (720, 1280):
        small = im.resize((width, round(h * width / w)), Image.LANCZOS) if width < w else im
        small.save(OUT / f'{n}-{width}.webp', 'WEBP', quality=80 if width == 720 else 78, method=6)
    tiny, b = im.resize((28, max(1, round(28 * h / w))), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.8)), io.BytesIO()
    tiny.save(b, 'WEBP', quality=60, method=6)
    x, y = look.get('at', (.5, .5))
    row = {'n': n, 'w': min(w, 1280), 'r': round(w / h, 3), 'x': x, 'y': y}
    if look.get('open'):
        row['u'], row['v'] = look['open']
    row['p'] = base64.b64encode(b.getvalue()).decode()
    return '{ ' + ', '.join(f'{k}: {json.dumps(v)}' for k, v in row.items()) + ' }'


def main(folder):
    OUT.mkdir(exist_ok=True)
    src = HERE / 'index.src.html'
    s = src.read_text(encoding='utf-8')
    # the recipes the app comes with, in their order
    recipes = {rid: slug(json.loads(f'"{name}"')) for rid, name in re.findall(r'"recipeId":\s*"([a-z0-9]{8})",\s*"recipeName":\s*"((?:[^"\\]|\\.)*)"', s)}
    by_name = {name: rid for rid, name in recipes.items()}
    found, seen = {}, set()
    for f in sorted(pathlib.Path(folder).rglob('*')):
        name = f.stem.lower().strip()
        if f.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
            continue
        base, number = re.match(r'(.*?)\s*(\d*)$', name).groups()
        rid, look = WHO.get(base) or by_name.get(slug(base)), LOOK.get(name, {})
        if not rid:
            print('no recipe called:', f.name)
        elif look is None:
            print('left out on purpose:', f.name)
        elif (rid, hashlib.sha1(f.read_bytes()).digest()) in seen:
            print('same picture twice:', f.name)
        else:
            seen.add((rid, hashlib.sha1(f.read_bytes()).digest()))
            found.setdefault(rid, []).append((look.get('order', int(number or 1)), f, look))
    rows = []
    for rid in recipes:
        if rid in found:
            pictures = sorted(found[rid], key=lambda p: p[0])
            key = rid if rid[0].isalpha() else json.dumps(rid)
            rows.append(f"  {key}: [{', '.join(prepare(f, look) for _, f, look in pictures)}]")
            print('ready:', ', '.join(f.name for _, f, _ in pictures))
    s, k = re.subn(r'const MEC_PHOTOS = \{.*?\n\};', lambda _: 'const MEC_PHOTOS = {\n' + ',\n'.join(rows) + '\n};', s, count=1, flags=re.S)
    assert k == 1, 'MEC_PHOTOS not found in index.src.html'
    src.write_text(s, encoding='utf-8')
    print(sum(map(len, found.values())), 'photos of', len(rows), 'recipes in the table. Now run: node build.mjs')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
