"""Recipe photos.   python3 photos.py <folder of pictures>      (needs: pip install pillow)

Reads every picture in the folder, and in the folders inside it, writes light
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
    'salmorejo de tomates': '0fdv137h', 'purée de pommes de terre': 'lcf7a83y',
}
# dishes without a fixed recipe: the photo appears by itself on any recipe with this word in its name
WAITING = {'sopaipilla'}
# how to frame a picture, all from 0 to 1 (a picture that isn't here is framed on its centre):
#   at     where the dish is: across, down
#   open   what to centre when the card is open, if that is something else
#   crop   use only this part: left, top, right, bottom
#   people the area around the heads, for a picture of people, in place of at and open: left, top, right, bottom.
#          The app keeps it in view and above the words.
#   hide   blur this part until it can't be read: left, top, right, bottom
#   order  its place, if not the number in its name
#   None   leave this picture out
LOOK = {
    'reverse engineered pavlova': dict(at=(.5, .52)),
    'reverse engineered pavlova 2': dict(people=(.43, .06, .735, .54)),
    'classic roman carbonara': dict(at=(.45, .5)),
    'cazuela coccion lenta': dict(at=(.44, .47)),
    'cazuela coccion lenta 2': dict(at=(.49, .47)),
    'bun bo xao': dict(at=(.4, .55)),
    'creme brulee': dict(at=(.46, .5)),
    'creme brulee 2': dict(at=(.55, .47)),
    'pebre': dict(at=(.49, .5)),
    'carbonada': dict(at=(.5, .45)),
    'empanada pino chilena': dict(at=(.55, .5)),
    'empanada pino chilena 2': dict(people=(.335, .04, .925, .5)),
    'empanada pino chilena 3': dict(at=(.48, .46)),
    'empanada pino chilena 4': dict(at=(.52, .5)),
    'ragu alla bolognese': dict(at=(.52, .46)),
    'torta tres leches': dict(at=(.52, .5)),
    'torta tres leches new': dict(at=(.5, .42), order=2),
    'torta tres leches new 2': None,
    'pancitos dulces 2': dict(people=(.465, .13, .73, .53)),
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
    'pesto2': dict(people=(.43, .05, .805, .4)),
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
    'steak tartare 2': dict(people=(.09, .055, 1.0, .35)),
    'salmorejo': dict(at=(.5, .44), crop=(.075, 0, .83, 1)),
    'chimichurri': dict(at=(.45, .5)),
    'torta tres leches 3': dict(people=(.352, .19, .8, .655)),
    'base de pino chileno': dict(at=(.42, .4)),
    'merengue italiano tradicional para reposteria de la katto': dict(at=(.48, .4)),
    'pancitos dulces de la katto': dict(people=(.4, .195, .73, .53), hide=(.6325, .565, .667, .648), order=3),
    'salsa bolognesa adaptado de la katto sin la cajita de salsa de tomate malloa': dict(at=(.5, .48)),
    'sofrito general para cocina chilena': dict(at=(.44, .5)),
    'cola de mono de la pao': dict(at=(.55, .56)),
    'scrambled eggs': dict(at=(.55, .47)),
    'sopaipilla': dict(at=(.48, .5)),
    'stir-fried minced beef with chillies and holy basil': dict(at=(.5, .5)),
    'noodle soup with chicken (phở gà)': dict(at=(.66, .48)),
    'stir-fried lemongrass beef with noodles (bún bò xào)': dict(at=(.53, .51)),
    'green papaya salad (nộm đu đủ xanh)': dict(at=(.49, .49)),
    'lentejas': dict(at=(.62, .63)),
    'papas doradas con romero': dict(at=(.5, .52)),
    'ensalada de atún': dict(at=(.5, .42)),
    'tortilla de porotos verdes': dict(at=(.48, .62)),
    'pescado blanco meuniere': dict(at=(.48, .49)),
    'mix de pimentones para tacos': dict(at=(.5, .47)),
    'purée de pommes de terre': dict(at=(.5, .47)),
    'tacos tex-mex': dict(at=(.43, .53)),
    'calzones rotos': dict(at=(.5, .47)),
    'quiche lorraine': dict(at=(.5, .47)),
    'salmorejo de tomates': dict(at=(.51, .54)),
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


def soften(im, part):
    """The picture with one part blurred. The blur has a soft edge, so it doesn't show as a box."""
    w, h = im.size
    x0, y0, x1, y1 = [round(v * size) for v, size in zip(part, (w, h, w, h))]
    m = 90
    box = (x0 - m, y0 - m, x1 + m, y1 + m)
    piece = im.crop(box)
    mask = Image.new('L', piece.size, 0)
    mask.paste(255, (m, m, m + x1 - x0, m + y1 - y0))
    mask = mask.filter(ImageFilter.MaxFilter(17)).filter(ImageFilter.GaussianBlur(7))
    im = im.copy()
    im.paste(Image.composite(piece.filter(ImageFilter.GaussianBlur(26)), piece, mask), box[:2])
    return im


def prepare(f, look):
    """Writes the light copies of one picture and returns its line for the table."""
    raw = f.read_bytes()
    im = srgb(ImageOps.exif_transpose(Image.open(io.BytesIO(raw))))
    w, h = im.size
    crop, hide, people = look.get('crop'), look.get('hide'), look.get('people')
    if hide:
        im = soften(im, hide)
    if crop:
        im = im.crop((round(crop[0] * w), round(crop[1] * h), round(crop[2] * w), round(crop[3] * h)))
        w, h = im.size
    # the name carries a fingerprint of the picture, so a new picture is never confused with a saved old one
    mark = hashlib.sha1(raw + (json.dumps(crop).encode() if crop else b'') + (b'hide' + json.dumps(hide).encode() if hide else b'')).hexdigest()[:6]
    n = f'{slug(f.stem)}-{mark}'
    for width in (720, 1280, 1920) if people else (720, 1280):   # faces are shown larger
        small = im.resize((width, round(h * width / w)), Image.LANCZOS) if width < w else im
        small.save(OUT / f'{n}-{width}.webp', 'WEBP', quality={720: 80, 1280: 78, 1920: 74}[width], method=6)
    tiny, b = im.resize((28, max(1, round(28 * h / w))), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.8)), io.BytesIO()
    tiny.save(b, 'WEBP', quality=60, method=6)
    x, y = look.get('at', (.5, .5))
    row = {'n': n, 'w': min(w, 1280), 'r': round(w / h, 3)}
    row.update({'b': list(people)} if people else {'x': x, 'y': y})
    if look.get('open') and not people:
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
    who, looks = ({slug(k): v for k, v in table.items()} for table in (WHO, LOOK))   # accents and punctuation don't matter
    found, seen = {}, set()
    for f in sorted(pathlib.Path(folder).rglob('*')):
        name = f.stem.lower().strip()
        if f.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
            continue
        base, number = re.match(r'(.*?)\s*(\d*)$', name).groups()
        rid, look = who.get(slug(base)) or by_name.get(slug(base)) or (f'name:{base}' if base in WAITING else None), looks.get(slug(name), {})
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
    for rid in [*recipes, *(f'name:{w}' for w in sorted(WAITING))]:
        if rid in found:
            pictures = sorted(found[rid], key=lambda p: p[0])
            key = rid if rid[0].isalpha() and ':' not in rid else json.dumps(rid)
            rows.append(f"  {key}: [{', '.join(prepare(f, look) for _, f, look in pictures)}]")
            print('ready:', ', '.join(f.name for _, f, _ in pictures))
    s, k = re.subn(r'const MEC_PHOTOS = \{.*?\n\};', lambda _: 'const MEC_PHOTOS = {\n' + ',\n'.join(rows) + '\n};', s, count=1, flags=re.S)
    assert k == 1, 'MEC_PHOTOS not found in index.src.html'
    src.write_text(s, encoding='utf-8')
    print(sum(map(len, found.values())), 'photos of', len(rows), 'dishes in the table. Now run: node build.mjs')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
