"""Draws docs/feature.png: the Issues window from a VM screenshot at 100% scale (tests/vm_guest.py
pictures, shots/01-issues.png) beside the name and what it does.

    uv run --with pillow tools/feature_graphic.py SHOT INTER_TTF_DIR docs/feature.png
"""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
F = sys.argv[2].rstrip('/') + '/Inter-'
W, H, S = 1280, 640, 2  # drawn at 2x, saved at 1x
src = Image.open(sys.argv[1]).convert('RGB')
pane = src.crop((847, 90, 1325, 693))  # the window and its border, at 100% scale
canvas = Image.new('RGB', (W * S, H * S))
d = ImageDraw.Draw(canvas)
top, bot = (16, 42, 67), (31, 78, 121)
for y in range(H * S):
    t = y / (H * S)
    d.line([(0, y), (W * S, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(top, bot)))
ph = 572 * S
pw = round(pane.width * ph / pane.height)
big = pane.resize((pw, ph), Image.LANCZOS)
px, py = W * S - pw - 70 * S, (H * S - ph) // 2
shadow = Image.new('L', canvas.size, 0)
ImageDraw.Draw(shadow).rounded_rectangle([px + 6 * S, py + 16 * S, px + pw + 6 * S, py + ph + 16 * S], 8 * S, fill=150)
shadow = shadow.filter(ImageFilter.GaussianBlur(22 * S))
canvas.paste((4, 12, 24), (0, 0), shadow)
canvas.paste(big, (px, py))
d = ImageDraw.Draw(canvas)
x = 80 * S
def font(w, size): return ImageFont.truetype(F + w + '.ttf', size * S)
# the labels: bring your own API key, open source
lf, lx = font('Bold', 15), x
for label, fill, ink in [('BRING YOUR OWN API KEY', (94, 196, 126), (10, 40, 30)),
                         ('OPEN-SOURCE AUTOHOTKEY SCRIPT', (242, 169, 59), (48, 30, 6))]:
    lw = d.textlength(label, font=lf)
    d.rounded_rectangle([lx, 96 * S, lx + lw + 32 * S, 130 * S], 17 * S, fill=fill)
    d.text((lx + 16 * S, 113 * S), label, font=lf, fill=ink, anchor='lm')
    lx += lw + 44 * S
d.text((x, 150 * S), 'Proofreader', font=font('Bold', 68), fill='white')
y = 250 * S
for line in ['AI proofreading for', 'radiology reports.']:
    d.text((x, y), line, font=font('SemiBold', 36), fill=(226, 236, 246)); y += 48 * S
y += 30 * S
for line in ['Finds dictation errors before you sign',
             'Apply puts the fix in place. Template fields stay.',
             'Proofread and sign, or proofread only',
             'PowerScribe 360, or any dictation program',
             'Your OpenRouter key, about 1 to 2 cents a report']:
    d.ellipse([x, y + 9 * S, x + 9 * S, y + 18 * S], fill=(94, 196, 126))
    d.text((x + 24 * S, y), line, font=font('Regular', 20), fill=(196, 212, 228)); y += 36 * S
canvas.resize((W, H), Image.LANCZOS).save(sys.argv[3], optimize=True)
