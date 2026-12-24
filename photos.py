"""Recipe photos.   python3 photos.py <folder of pictures>      (needs: pip install pillow)

Reads every picture whose name is listed below, writes two light copies of it to
photos/, and updates the MEC_PHOTOS table in index.src.html. Then run build.mjs.

To add a photo: put it in the folder, add its line to WHO, and run this again.
"""
import sys, pathlib, json, hashlib, io, base64, unicodedata, re
from PIL import Image, ImageOps, ImageCms, ImageFilter

# file name without its ending: (recipe id, where the dish is: across, down, from 0 to 1)
WHO = {
    'reverse engineered pavlova': ('nposlv3u', .50, .52),
    'classic roman carbonara':    ('ylk9siou', .45, .50),
    'cazuela coccion lenta':      ('127vfi2s', .44, .47),
    'bun bo xao':                 ('w0gjfq3j', .40, .55),
    'creme brulee':               ('1cp93np5', .46, .50),
    'pebre':                      ('wrglees3', .49, .50),
    'torta tres leches':          ('f9s6ryvp', .52, .50),
    'lomo saltado':               ('ok48nd53', .50, .55),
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

def main(folder):
    OUT.mkdir(exist_ok=True)
    rows = []
    for f in sorted(pathlib.Path(folder).iterdir()):
        name = f.stem.lower().strip()
        if f.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp'):
            continue
        if name not in WHO:
            print('not listed in WHO, left out:', f.name)
            continue
        rid, x, y = WHO[name]
        raw = f.read_bytes()
        im = srgb(ImageOps.exif_transpose(Image.open(io.BytesIO(raw))))
        w, h = im.size
        # the name carries a fingerprint of the picture, so a new picture is never confused with a saved old one
        n = f'{slug(name)}-{hashlib.sha1(raw).hexdigest()[:6]}'
        for width in (720, 1280):
            small = im.resize((width, round(h * width / w)), Image.LANCZOS) if width < w else im
            small.save(OUT / f'{n}-{width}.webp', 'WEBP', quality=80 if width == 720 else 78, method=6)
        tiny, b = im.resize((28, max(1, round(28 * h / w))), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.8)), io.BytesIO()
        tiny.save(b, 'WEBP', quality=60, method=6)
        key = rid if rid[0].isalpha() else json.dumps(rid)
        rows.append(f'  {key}: {{ n: "{n}", w: {min(w, 1280)}, r: {round(w / h, 3)}, x: {x}, y: {y}, p: "{base64.b64encode(b.getvalue()).decode()}" }}')
        print('ready:', f.name)
    src = HERE / 'index.src.html'
    s = src.read_text(encoding='utf-8')
    s, k = re.subn(r'const MEC_PHOTOS = \{.*?\n\};', lambda _: 'const MEC_PHOTOS = {\n' + ',\n'.join(rows) + '\n};', s, count=1, flags=re.S)
    assert k == 1, 'MEC_PHOTOS not found in index.src.html'
    src.write_text(s, encoding='utf-8')
    print(len(rows), 'photos in the table. Now run: node build.mjs')

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
