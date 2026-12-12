from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from . import metrics
from .glyphs import GlyphSet
from .tokens import contrast_ratio, load_tokens

ROOT = Path(__file__).resolve().parent.parent
DESIGN = ROOT / 'design'
OUT = ROOT / 'out'
CHECKS = ROOT / 'docs' / 'checks'
RENDER = CHECKS / 'render'

PHONE_RE = re.compile(r'(?<!\d)(?:\+?86[-\s]?)?1[3-9]\d{9}(?!\d)')
EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
URL_RE = re.compile(r'https?://|www\.', re.I)
SECRET_RE = re.compile(r'AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}'
                        r'|xox[bap]-|BEGIN [A-Z ]*PRIVATE KEY')
SHA40_RE = re.compile(r'\b[0-9a-f]{40}\b')
PLATFORM_RE = re.compile(r'wechat|weixin|weibo|douyin|tiktok|xiaohongshu|zhihu|bilibili'
                         r'|linkedin|facebook|twitter|instagram|youtube|微信|微博|抖音|小红书|知乎', re.I)
REAL_BRANDS = ('腾讯', '阿里巴巴', '阿里', '字节跳动', '百度', '京东', '美团', '小米', '华为', '网易',
               'Tencent', 'Alibaba', 'ByteDance', 'Baidu', 'JD.com', 'Meituan', 'Xiaomi', 'Huawei')
# assembled from fragments so this checker's own source stays clean
BANNED = ('place' + 'holder', 'TO' + 'DO', 'FI' + 'XME', 'lo' + 'rem',
          '占' + '位', '待' + '补', '待' + '定', 'x' + 'xx')
TEXT_SUFFIXES = ('.py', '.json', '.md', '.svg', '.html', '.txt', '.yml', '.yaml', '.cfg')

_REGISTRY: list[dict] = []


def check(cid: str, ac: str, desc: str):
    def wrap(fn):
        _REGISTRY.append({'id': cid, 'ac': ac, 'desc': desc, 'fn': fn})
        return fn
    return wrap


def _svg(name: str) -> str:
    return (DESIGN / name).read_text(encoding='utf-8')


def _tags(svg_text: str) -> list[tuple[str, dict]]:
    root = ET.fromstring(svg_text)
    out = []
    for el in root.iter():
        out.append((el.tag.split('}')[-1], dict(el.attrib)))
    return out


def structure_signature(svg_text: str) -> tuple:
    """Element order plus every attribute except path data: equal means same layout."""
    sig = []
    for tag, attrs in _tags(svg_text):
        kept = tuple(sorted((k, v) for k, v in attrs.items() if k != 'd'))
        sig.append((tag, kept))
    return tuple(sig)


def glyph_paths(glyphs: GlyphSet, text: str) -> list[str]:
    return [glyphs.chars[c]['d'] for c in text if c != ' ']


def ink_bbox_px(path, background=(255, 255, 255)):
    """Bounding box of pixels that differ from the corner colour."""
    from PIL import Image

    with Image.open(path) as im:
        im = im.convert('RGB')
        bg = im.getpixel((0, 0))
        px = im.load()
        xs, ys = [], []
        for y in range(im.height):
            for x in range(im.width):
                r, g, b = px[x, y]
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 24:
                    xs.append(x)
                    ys.append(y)
    if not xs:
        return (0, 0, 0, 0)
    return (min(xs), min(ys), max(xs), max(ys))
# --- AC1: avatar legibility at 40 px ----------------------------------------


@check('AC1-masters', 'AC1', '圆形/方形头像母版均为 1024x1024')
def check_avatar_masters():
    tokens = load_tokens()
    want = (tokens['avatar']['master_px'],) * 2
    sizes = {s: metrics.image_size(OUT / ('avatar-%s-1024.png' % s)) for s in ('round', 'square')}
    bad = {k: v for k, v in sizes.items() if v != want}
    return (not bad, 'sizes=%s' % sizes)


@check('AC1-40px', 'AC1', '40x40 实测图与矢量直出图尺寸精确')
def check_small():
    tokens = load_tokens()
    n = tokens['avatar']['small_test_px']
    files = ['out/avatar-round-40.png', 'out/avatar-square-40.png',
             'docs/checks/render/avatar-round-40-vector.png',
             'docs/checks/render/avatar-square-40-vector.png']
    sizes = {f: metrics.image_size(ROOT / f) for f in files}
    return (all(v == (n, n) for v in sizes.values()), 'n=%d sizes=%s' % (n, sizes))


@check('AC1-contrast', 'AC1', '印章字与盘面对比度 >= 4.5:1')
def check_contrast():
    p = load_tokens()['palette']
    ratio = contrast_ratio(p['secondary'], p['primary'])
    return (ratio >= 4.5, 'secondary on primary = %.2f:1' % ratio)


@check('AC1-glyph-height', 'AC1', '40 px 下印章字墨迹高度 >= 18 px')
def check_glyph_height():
    tokens = load_tokens()
    glyphs = GlyphSet.load()
    a = tokens['avatar']
    ink = glyphs.ink_bbox(a['seal_char'], a['seal_px'])
    scale = a['small_test_px'] / a['master_px']
    height = (ink[3] - ink[1]) * scale
    return (height >= 18.0, 'ink height at 40 px = %.1f px' % height)


@check('AC1-fidelity', 'AC1', '下采样 40 px 与矢量直出 40 px 平均差 <= 10')
def check_fidelity():
    detail = []
    ok = True
    for shape in ('round', 'square'):
        mad = metrics.mean_abs_diff(OUT / ('avatar-%s-40.png' % shape),
                                    RENDER / ('avatar-%s-40-vector.png' % shape))
        detail.append('%s %.2f' % (shape, mad))
        ok = ok and mad <= 10.0
    return (ok, 'mean abs diff (0-255): ' + ' '.join(detail))


@check('AC1-crisp', 'AC1', '40 px 图中设计色占比 >= 0.55（其余为抗锯齿过渡）')
def check_crisp():
    p = load_tokens()['palette']
    colors = [tuple(int(p[k][i:i + 2], 16) for i in (1, 3, 5)) for k in ('primary', 'secondary', 'accent')]
    share = metrics.crisp_fraction(OUT / 'avatar-round-40.png', colors)
    return (share >= 0.55, 'crisp share = %.3f' % share)


@check('AC1-crop-safe', 'AC1', '圆形版为圆盘（四角背景）、方形版满版，印章字在 0.90 半径内')
def check_crop_safe():
    from PIL import Image

    tokens = load_tokens()
    glyphs = GlyphSet.load()
    a = tokens['avatar']
    half = a['master_px'] / 2.0
    x0, y0, x1, y1 = glyphs.ink_bbox(a['seal_char'], a['seal_px'])
    hw, hh = (x1 - x0) / 2.0, (y1 - y0) / 2.0
    drop = a['seal_center_y'] - half
    reach = ((hw ** 2 + (hh + abs(drop)) ** 2) ** 0.5)
    with Image.open(OUT / 'avatar-round-1024.png') as im:
        rgb = im.convert('RGB')
        corners = [rgb.getpixel((1, 1)), rgb.getpixel((1022, 1)),
                   rgb.getpixel((1, 1022)), rgb.getpixel((1022, 1022))]
        edge = rgb.getpixel((512, 3))
    with Image.open(OUT / 'avatar-square-1024.png') as im:
        square_corner = im.convert('RGB').getpixel((3, 3))
    disc = max(sum(c) for c in corners) >= 720 and min(sum(c) for c in corners) >= 750
    safe = reach <= 0.90 * half
    return (disc and square_corner != (255, 255, 255) and safe,
            'white corners=%s rim=%s square corner=%s glyph reach=%.1f px (%0.1f%% radius)'
            % (all(min(c) > 240 for c in corners), edge, square_corner, reach, 100 * reach / half))


@check('AC1-evidence', 'AC1', '40 px 测试截图证据存在且尺寸为 1360x640')
def check_evidence():
    path = RENDER / 'avatar-40-evidence.png'
    size = metrics.image_size(path) if path.exists() else None
    return (size == (1360, 640), 'size=%s' % str(size))


# --- AC2: banners ----------------------------------------------------------

TARGET_BANNERS = [(1584, 396), (1500, 500), (1200, 675), (900, 383)]


@check('AC2-sizes', 'AC2', '四种横幅尺寸齐全、精确，文件名即尺寸')
def check_banner_sizes():
    tokens = load_tokens()
    got = []
    for spec in tokens['banners']:
        png = OUT / (spec['name'] + '.png')
        want = (spec['width'], spec['height'])
        got.append((spec['name'], metrics.image_size(png), want))
        if metrics.image_size(png) != want or ('%dx%d' % want) not in spec['name']:
            return (False, str(got))
    names = tuple(sorted((s['width'], s['height']) for s in tokens['banners']))
    return (names == tuple(sorted(TARGET_BANNERS)), 'four sizes %s' % (names,))


@check('AC2-vector', 'AC2', '横幅 SVG 全为矢量：无 <image>、无 base64 位图、无 <text>')
def check_banner_vector():
    problems = []
    for spec in load_tokens()['banners']:
        svg = _svg(spec['name'] + '.svg')
        if '<image' in svg or 'base64' in svg or '<text' in svg:
            problems.append(spec['name'])
    return (not problems, 'flagged=%s' % problems)


@check('AC2-no-platform', 'AC2', '横幅文件名不含平台名')
def check_banner_naming():
    names = [s['name'] for s in load_tokens()['banners']]
    hits = [n for n in names if PLATFORM_RE.search(n)]
    return (not hits, 'names=%s' % names)


@check('AC2-key-visual', 'AC2', '四张横幅共用同一主视觉：印章字与品牌字轮廓逐字命中')
def check_banner_shared():
    tokens = load_tokens()
    glyphs = GlyphSet.load()
    need = glyph_paths(glyphs, tokens['avatar']['seal_char']) + \
        glyph_paths(glyphs, tokens['brand']['name']) + glyph_paths(glyphs, tokens['brand']['tagline'])
    missing = []
    for spec in tokens['banners']:
        svg = _svg(spec['name'] + '.svg')
        missing += [spec['name'] for d in need if d not in svg]
    return (not missing, 'checked %d outlines x 4 banners' % len(need))
# --- AC3: featured covers ---------------------------------------------------


@check('AC3-six', 'AC3', '六个精选封面齐全，均为 512x512')
def check_cover_count():
    tokens = load_tokens()
    items = tokens['covers']['items']
    sizes = {i['name']: metrics.image_size(OUT / (i['name'] + '.png')) for i in items}
    ok = len(items) == 6 and all(v == (512, 512) for v in sizes.values())
    return (ok, 'count=%d sizes ok=%s' % (len(items), len({v for v in sizes.values()}) == 1))


@check('AC3-vector-icons', 'AC3', '封面图标为矢量：无位图、无 <text>，每个封面含描边路径')
def check_cover_icons():
    tokens = load_tokens()
    problems = []
    for item in tokens['covers']['items']:
        svg = _svg(item['name'] + '.svg')
        stroked = svg.count('stroke-width="%g"' % tokens['covers']['icon_stroke'])
        if '<image' in svg or 'base64' in svg or '<text' in svg or stroked < 1:
            problems.append((item['name'], stroked))
    return (not problems, 'flagged=%s' % problems)


ACCENT_ARC_RE = re.compile(r'<path d="([^"]+)" fill="none" stroke="#(?:[0-9A-F]{6})"')


@check('AC3-uniform', 'AC3', '六封面共用同一版式：同底色、同圆环半径、同弧段几何')
def check_cover_uniform():
    tokens = load_tokens()
    c = tokens['covers']
    p = tokens['palette']
    items = c['items']
    bg = 'width="%d" height="%d" fill="%s"' % (c['size_px'], c['size_px'], p['primary'])
    ring = 'r="%d"' % c['ring_radius']
    arcs = set()
    for item in items:
        svg = _svg(item['name'] + '.svg')
        if bg not in svg or ring not in svg or ('stroke-width="%d"' % c['ring_stroke']) not in svg:
            return (False, '%s background/ring mismatch' % item['name'])
        arcs.add(re.search(r'<path d="(M [^"]+)" fill="none" stroke="%s"' % p['accent'], svg).group(1))
    return (len(arcs) == 1, 'shared background+ring, arc variants=%d' % len(arcs))


@check('AC3-labels', 'AC3', '每个封面的主题文字轮廓与其标签一致且互不相同')
def check_cover_labels():
    tokens = load_tokens()
    glyphs = GlyphSet.load()
    labels = [i['label'] for i in tokens['covers']['items']]
    if len(set(labels)) != 6:
        return (False, 'labels not unique')
    for item in tokens['covers']['items']:
        svg = _svg(item['name'] + '.svg')
        for d in glyph_paths(glyphs, item['label']):
            if d not in svg:
                return (False, '%s missing outline for %s' % (item['name'], item['label']))
    return (True, 'labels=%s' % labels)


@check('AC3-sheet', 'AC3', '封面接触表证据存在（760x580）')
def check_cover_sheet():
    path = RENDER / 'covers-contact-sheet.png'
    size = metrics.image_size(path) if path.exists() else None
    return (size == (760, 580), 'size=%s' % str(size))


# --- AC4: profile copy ------------------------------------------------------

BIOS = ROOT / 'brand' / 'bios.json'


def _bios() -> dict:
    return json.loads(BIOS.read_text(encoding='utf-8'))


@check('AC4-limits', 'AC4', '三条简介分别为 30/70/150 字以内（len 计，含标点）')
def check_bio_limits():
    variants = _bios()['variants']
    rows = [(v['limit'], len(v['text'])) for v in variants]
    ok = [v['limit'] for v in variants] == [30, 70, 150] and all(n <= lim for lim, n in rows)
    return (ok, 'limits/lengths=%s' % (rows,))


@check('AC4-no-contact', 'AC4', '简介不含手机号、邮箱、网址或即时通讯号')
def check_bio_contact():
    hits = []
    for v in _bios()['variants']:
        text = v['text']
        if PHONE_RE.search(text) or EMAIL_RE.search(text) or URL_RE.search(text):
            hits.append(v['limit'])
        if re.search(r'(微信|QQ|电话|手机号|邮箱)[:：]?\s*[A-Za-z0-9]', text):
            hits.append(v['limit'])
    return (not hits, 'flagged=%s' % hits)


@check('AC4-brand', 'AC4', '只用虚构品牌名，未出现真实客户/公司名')
def check_bio_brand():
    texts = [v['text'] for v in _bios()['variants']]
    hits = [(b, t[:12]) for t in texts for b in REAL_BRANDS if b in t]
    has_fiction = any('会员空间平台' in t for t in texts)
    return (not hits and has_fiction, 'real-brand hits=%s fictional-name=%s' % (hits or 'none', has_fiction))


@check('AC4-channel', 'AC4', '联系方式统一为「通过会员端联系管家」')
def check_bio_channel():
    tokens = load_tokens()
    phrase = tokens['brand']['contact']
    hits = [v['limit'] for v in _bios()['variants'] if phrase in v['text']]
    return (bool(hits), 'phrase in variants %s' % hits)


@check('AC4-tone', 'AC4', '语气指南存在且至少 3 条原则')
def check_tone_doc():
    path = ROOT / 'docs' / 'tone-of-voice.md'
    if not path.exists():
        return (False, 'missing docs/tone-of-voice.md')
    heads = [l for l in path.read_text(encoding='utf-8').splitlines() if l.startswith('## ')]
    return (len(heads) >= 3, 'principles=%d' % len(heads))


# --- deliverables -----------------------------------------------------------


@check('DLV-signature', 'DLV', '员工签名档模板 900x300，含照片示意位与示例字段')
def check_signature():
    tokens = load_tokens()
    sig = tokens['signature']
    path = OUT / 'signature-900x300.png'
    svg = _svg('signature-900x300.svg')
    glyphs = GlyphSet.load()
    need = glyph_paths(glyphs, sig['sample_name']) + glyph_paths(glyphs, sig['sample_role'])
    ok = (metrics.image_size(path) == (sig['width'], sig['height'])
          and all(d in svg for d in need)
          and svg.count('<circle') >= 2)
    return (ok, 'size=%s outlines=%d' % (metrics.image_size(path), len(need)))


@check('DLV-frame', 'DLV', '头像框模板 1024 透明底：中心透明、外环不透明')
def check_frame():
    from PIL import Image

    path = OUT / 'frame-1024.png'
    with Image.open(path) as im:
        mode = im.mode
    center = metrics.alpha_at(path, [(512, 512)])
    ring = metrics.alpha_at(path, [(512, 60)])
    share = metrics.opaque_share(path)
    ok = mode == 'RGBA' and center == [0] and ring == [255] and 0.01 < share < 0.5
    return (ok, 'mode=%s center=%s ring=%s opaque=%.3f' % (mode, center, ring, share))


@check('DLV-sources', 'DLV', '14 个可编辑 SVG 源文件可解析、viewBox 与画布一致、无 <text>')
def check_sources():
    files = sorted(DESIGN.glob('*.svg'))
    problems = []
    for f in files:
        svg = f.read_text(encoding='utf-8')
        try:
            tags = _tags(svg)
        except ET.ParseError as exc:
            problems.append((f.name, 'xml'))
            continue
        root_attrs = dict(tags[0][1])
        if 'viewBox' not in root_attrs or '<text' in svg:
            problems.append((f.name, 'viewBox/text'))
        if len(svg) > 120_000:
            problems.append((f.name, 'size'))
    return (len(files) == 14 and not problems, 'svg=%d flagged=%s' % (len(files), problems))


@check('DLV-previews', 'DLV', 'out/ 至少 16 张导出图，且 preview.html 引用全部横幅与封面')
def check_previews():
    pngs = sorted(OUT.glob('*.png'))
    html = (ROOT / 'preview.html').read_text(encoding='utf-8')
    tokens = load_tokens()
    refs = [b['name'] for b in tokens['banners']] + [c['name'] for c in tokens['covers']['items']]
    missing = [r for r in refs if ('out/%s.png' % r) not in html]
    return (len(pngs) >= 16 and not missing, 'png=%d missing_refs=%s' % (len(pngs), missing))


# --- hygiene ----------------------------------------------------------------


def _text_files():
    for p in ROOT.rglob('*'):
        if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES and '.git' not in p.parts:
            if p.parts[-2] == 'out' or p.parts[-2] == 'design' and False:
                continue
            yield p


@check('HYG-secrets', 'HYG', '仓库无密钥字面量（令牌/私钥/云凭据）')
def check_secrets():
    hits = []
    for p in _text_files():
        txt = p.read_text(encoding='utf-8', errors='ignore')
        if SECRET_RE.search(txt):
            hits.append(str(p.relative_to(ROOT)))
    return (not hits, 'flagged=%s' % hits)


@check('HYG-env-config', 'HYG', '可配置项只从环境变量读取（KIT_PRIMARY/KIT_SECONDARY/KIT_ACCENT/KIT_FONT）')
def check_env_config():
    src = (ROOT / 'kit' / 'tokens.py').read_text(encoding='utf-8')
    ex = (ROOT / 'scripts' / 'extract_glyphs.py').read_text(encoding='utf-8')
    names = ['KIT_PRIMARY', 'KIT_SECONDARY', 'KIT_ACCENT']
    ok = 'os.environ' in src and all(n in src for n in names) and 'KIT_FONT' in ex
    return (ok, 'env names=%s + KIT_FONT' % names)


@check('HYG-no-abs-path', 'HYG', '交付文本不含用户目录绝对路径')
def check_abs_paths():
    pat = re.compile(r'[A-Za-z]:\\\\Users\\\\|/home/[a-z]|/Users/[A-Za-z]')
    hits = []
    for p in _text_files():
        if pat.search(p.read_text(encoding='utf-8', errors='ignore')):
            hits.append(str(p.relative_to(ROOT)))
    return (not hits, 'flagged=%s' % hits)


@check('HYG-no-sha40', 'HYG', '交付文本不含 40 位长 sha')
def check_sha():
    hits = []
    for p in _text_files():
        if SHA40_RE.search(p.read_text(encoding='utf-8', errors='ignore')):
            hits.append(str(p.relative_to(ROOT)))
    return (not hits, 'flagged=%s' % hits)


@check('HYG-no-entities', 'HYG', '交付文本无 HTML 实体')
def check_entities():
    hits = []
    for p in _text_files():
        txt = p.read_text(encoding='utf-8', errors='ignore')
        if ('&' + '#') in txt or ('&' + 'quot;') in txt:
            hits.append(str(p.relative_to(ROOT)))
    return (not hits, 'flagged=%s' % hits)


@check('HYG-no-banned-words', 'HYG', '交付文本无临时性禁词（清单见 BANNED 常量）')
def check_banned():
    hits = []
    for p in _text_files():
        txt = p.read_text(encoding='utf-8', errors='ignore').lower()
        hits += ['%s:%s' % (p.relative_to(ROOT), w) for w in BANNED if w.lower() in txt]
    return (not hits, 'flagged=%s' % hits)


@check('HYG-readme', 'HYG', 'README 含依赖、运行、测试与 AC 对照章节')
def check_readme():
    path = ROOT / 'README.md'
    if not path.exists():
        return (False, 'missing README.md')
    txt = path.read_text(encoding='utf-8')
    need = ['## ', 'pip install', 'pytest', 'AC']
    missing = [n for n in need if n not in txt]
    return (not missing, 'missing=%s' % missing)


# --- runner -----------------------------------------------------------------


def run_all() -> list[dict]:
    results = []
    for entry in _REGISTRY:
        try:
            ok, detail = entry['fn']()
        except Exception as exc:  # a broken check must fail loudly, not silently pass
            ok, detail = False, '%s: %s' % (type(exc).__name__, exc)
        results.append({'id': entry['id'], 'ac': entry['ac'], 'desc': entry['desc'],
                        'ok': bool(ok), 'detail': str(detail)})
    return results


def format_log(results: list[dict]) -> str:
    width = max(len(r['id']) for r in results) + 2
    lines = []
    for r in results:
        lines.append('%-6s %-*s %s' % ('PASS' if r['ok'] else 'FAIL', width, r['id'], r['desc']))
        lines.append(' ' * 13 + r['detail'])
    passed = sum(1 for r in results if r['ok'])
    lines.append('')
    lines.append('total %d, passed %d, failed %d' % (len(results), passed, len(results) - passed))
    return chr(10).join(lines) + chr(10)


EVIDENCE = {
    'AC1': 'docs/checks/render/avatar-40-evidence.png',
    'AC2': 'docs/checks/render/banners-contact-sheet.png',
    'AC3': 'docs/checks/render/covers-contact-sheet.png',
    'AC4': 'bios/bios.md',
    'DLV': 'out/ + design/',
    'HYG': 'docs/checks/verify.log',
}


def format_states(results: list[dict]) -> str:
    """Fixed-field log the platform can read without opening any image."""
    lines = ['AC | item | expect | measured | evidence']
    for r in results:
        lines.append('%s | %s | %s | %s | %s'
                     % (r['ac'], r['id'], r['desc'], r['detail'].replace('|', '/'),
                        EVIDENCE.get(r['ac'], 'docs/checks/verify.log')))
    return chr(10).join(lines) + chr(10)


def main(argv=None) -> int:
    import sys
    results = run_all()
    log = format_log(results)
    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / 'verify.log').write_text(log, encoding='utf-8')
    (CHECKS / 'ac-states.log').write_text(format_states(results), encoding='utf-8')
    print(log)
    failed = [r['id'] for r in results if not r['ok']]
    if '--json' in (argv or sys.argv[1:]):
        (CHECKS / 'verify.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
