# 타일맵 레이어 합치기 (성능): 원본 .tl (에디터에서 레이어별로 고치는 맵) → 레이어 한 장짜리 *_f.tl (게임이 씀)
#   엔진은 타일맵 레이어마다 맵 크기 그림 한 장을 매 프레임 화면 가득 그림 → 보라매숲 · 1번도로 · 유풍시티는 3 장 · 방은 2 장
#   타일맵 레이어는 모두 캐릭터보다 아래 (레이어 -1000 + n) 라 합쳐도 보이는 것은 같음 → 칸마다 레이어 텍스쳐를 아래부터 겹친 새 텍스쳐 (조합마다 하나)
#   콜라이더 = 겹친 칸 중 하나라도 막힘 · 오를 수 있는 칸 (climb) = 하나라도 climb (엔진의 tlSolid 와 같은 결과)
#   맵을 고친 뒤 (assets/maps/*.tl) 다시 돌릴 것: python3 fxsrc/flatten_maps.py
import json, base64, io, os, glob
from PIL import Image
GAME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "aj6", "Pokémon - KeiKan")
def dec(uri): return Image.open(io.BytesIO(base64.b64decode(uri.split(',', 1)[1]))).convert('RGBA')
def enc(im):
    b = io.BytesIO(); im.save(b, 'PNG', optimize=True); return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
for src in sorted(glob.glob(os.path.join(GAME, 'assets/maps/*.tl'))):
    if src.endswith('_f.tl'): continue
    d = json.load(open(src, encoding='utf-8'))
    n, ts = d['width'] * d['height'], d['tileSize']
    tex = {t['index']: t for t in d['textures']}
    vis = [L for L in d['layers'] if L.get('visible', True)]
    combo, out_tex, tiles = {}, [], []
    for i in range(n):
        key = tuple(L['tiles'][i] for L in vis if L['tiles'][i] >= 0)
        if not key: tiles.append(-1); continue
        if key not in combo:
            im = Image.new('RGBA', (ts, ts), (0, 0, 0, 0))
            for v in key: im.alpha_composite(dec(tex[v]['data']).resize((ts, ts), Image.NEAREST))
            k = len(out_tex)
            out_tex.append({'index': k, 'name': '+'.join(tex[v]['name'] for v in key), 'file': 'flat%d.png' % k,
                            'collider': any(tex[v].get('collider') for v in key), 'climb': any(tex[v].get('climb') for v in key), 'data': enc(im)})
            combo[key] = k
        tiles.append(combo[key])
    f = dict(d); f['textures'] = out_tex; f['layers'] = [{'name': '합친 레이어', 'visible': True, 'tiles': tiles}]
    dst = src[:-3] + '_f.tl'
    open(dst, 'w', encoding='utf-8').write(json.dumps(f, ensure_ascii=False, indent=1))
    print(os.path.basename(src), '레이어', len(vis), '→ 1 · 텍스쳐', len(d['textures']), '→', len(out_tex), '·', os.path.getsize(src), '→', os.path.getsize(dst))
