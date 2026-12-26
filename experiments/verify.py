"""离线复核《铁板神数里的 12,000 个号码》。Python 3.9+，只读本包数据。"""
import argparse
import hashlib
import re
import csv
import math
from collections import Counter
from graphlib import TopologicalSorter, CycleError
from itertools import product, permutations
from pathlib import Path
from urllib.parse import urlsplit, unquote

DATA = Path(__file__).resolve().parents[1] / "data"
ANIMALS = "鼠牛虎兔龙蛇马羊猴鸡狗猪"
LIBS = "甲乙丙"


def read(name, size):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == size, (name, len(rows), size)
    return rows


def total(rows, field):
    assert all(r[field] in {"0", "1"} for r in rows), field
    return sum(int(r[field]) for r in rows)


def parent(father, mother):
    order = father + ANIMALS.replace(father, "")
    return 9024 + 120 * ANIMALS.index(father) + 10 * order.index(mother)


def show_pair(father, mother):
    number = parent(father, mother)
    row, = [r for r in read("parents", 144) if int(r["号"]) == number]
    assert row["父"] + row["母"] == father + mother
    order = father + ANIMALS.replace(father, "")
    print(f"父{father} 母{mother}　母肖次序（从 0 数） {order}")
    print(f"9024 + 120 × {ANIMALS.index(father)} + 10 × {order.index(mother)} = {number}")
    spellings = dog_glyphs()
    labels = []
    for lib in LIBS:
        word = spellings.get((str(number), lib),row[lib])
        labels.append(word)
        print(f"{lib}库　" + (f"父{word[0]}母{word[1]}" if len(word)==2 else word))
    if any('犬' in word for word in labels):
        print("原录的“犬”字照留，统计时与“狗”计作同一生肖。")
    print("驿马或贵人表示此处另有主题。")


def check_parents():
    rows = read("parents", 144)
    assert {r["父"] + r["母"] for r in rows} == {a+b for a,b in product(ANIMALS, repeat=2)}
    assert {int(r["号"]) for r in rows} == set(range(9024, 10455, 10))
    assert parent("牛", "龙") == 9184 and parent("牛", "鼠") == 9154
    assert parent("鸡", "狗") == 10204
    for r in rows:
        p = parent(r["父"], r["母"])
        assert (p, p + 902, p + 151) == tuple(int(r[k]) for k in ("号","手足号","夫龄首号"))
    # 9094 按未羊读，犬已统一写成狗。其余疑字保留，分别检查每个不同位置。
    snake = dict(zip(range(9624, 9735, 10), ("驿马·"+x for x in BRANCH)))
    rooster = dict(zip(range(10104, 10215, 10), ("贵人·"+x for x in ANIMALS)))
    differences = [{}, {9134:"缺父·母猪", **snake, **rooster},
                   {9054:"父母属兔", 9734:"龙猪", 9774:"马牛", 9784:"马蛇",
                    10074:"父猴母鸣", 10234:"狗猪"}]
    same, joint = [], []
    for lib, exceptions, topics in zip(LIBS, differences, [(3,23),(2,28),(5,24)]):
        diff = {int(r["号"]):r[lib] for r in rows
                if r[lib].replace("父鼠母未","鼠羊") != r["父"] + r["母"]}
        assert diff == exceptions, (lib, diff)
        assert [r["号"] for r in rows if r[lib]=="父鼠母未"] == ([] if lib=="甲" else ["9094"])
        same.append(len(rows)-len(diff))
        a, b = lib+"手足题", lib+"夫龄题"
        assert (total(rows, a),total(rows, b)) == topics
        both = [int(r["号"]) for r in rows if r[a]==r[b]=="1"]
        assert both == [9184]
        joint.append(both[0])
    print("父母表｜甲、乙、丙相合格数（各 144 格）", *same)
    print("固定加数｜两题同时落在对应主题的起点（甲、乙、丙）", *joint)


def check_editions():
    rows = read("text", 12000)
    assert sorted(int(r["号"]) for r in rows) == list(range(1001, 13001))
    keys = "甲乙 甲丙 乙丙 简甲乙 简甲丙 简乙丙 简三同".split()
    counts = [total(rows, k) for k in keys]
    assert counts == [188,193,112,6914,7038,7208,5427]
    for r in rows:
        assert int(r["简三同"]) == int(all(r[k]=="1" for k in keys[3:6]))
    print("同号同文｜原字三对、归一三对、三库归一同文", *counts)
    pairs = read("pairs", 180)
    totals = []
    for lib in LIBS:
        block = [r for r in pairs if r["库"] == lib]
        assert len(block) == len({r["名义干支"] for r in block}) == 60
        for r in block:
            stem, branch = r["名义干支"]
            j, t = BRANCH.index(branch), "甲乙丙丁戊己庚辛壬癸".index(stem)
            assert j % 2 == t % 2
            delta = 50*j + 10*(t//2)
            assert (int(r["同庚号"]), int(r["妻号"])) == (11003 + delta, 9767 + delta)
        totals.append(total(block, "两侧同见名义干支"))
    assert totals == [60,49,55]
    print("相距 1236｜两端同见目标干支（各 60 格）", *totals)


def check_steps():
    rows = read("steps", 4)
    assert [r["组"] for r in rows] == ["十年","癸亥年","戊午月","己巳月"]
    seq = [list(map(int,r["号列"].split("/"))) for r in rows]
    assert list(map(len, seq)) == [6,3,4,3]
    assert all(math.gcd(*(v-s[0] for v in s)) == 96 for s in seq)
    assert [s[0] % 96 for s in seq] == [79,88,95,9]
    centres = [set.intersection(*[{v+96*i for i in range(-4,5)} for v in s]) for s in seq]
    assert list(map(len, centres)) == [2,7,6,6]
    stat = Counter()
    for a,b,c,d in product(*centres):
        limited = all(1 <= x <= 20 for x in (b-a,c-b,d-b))
        order = TopologicalSorter()
        # 前后步位须保留相对次序。若构成有向环，就排不出共同顺序。
        for s,k in zip(seq,(a,b,c,d)):
            positions = [(v-k)//96 for v in s]
            for x,y in zip(positions,positions[1:]):
                order.add(y,x)
        try:
            order.prepare()
            valid = True
        except CycleError:
            valid = False
        stat["all"] += 1
        stat["ok"] += valid
        stat["limited"] += limited
        stat["both"] += valid and limited
    assert [stat[k] for k in ("all","ok","limited","both")] == [504,17,2,0]
    print("步长 96｜容许共同次序",stat["ok"],"/",stat["all"],"限制增量后",stat["both"],"/",stat["limited"])


def check_stages():
    assert all(len({((x+j)%12)%3 for j in (4,8,6)}) == 3 for x in range(12))
    stages = read("stages",72)
    methods = product(["指定","定表卦"],["书宫同","重排同"])
    for (source,key),expected in zip(methods,[(35,11),(32,10),(28,8),(25,7)]):
        rows = [r for r in stages if r["卦"]==source]
        by_case = [[r for r in rows if int(r["例"])==i] for i in range(1,13)]
        assert all(len(g)==3 and {r["栏"] for r in g}=={"1","2","3"} for g in by_case)
        result = total(rows,key), sum(total(g,key)==3 for g in by_case)
        assert result == expected
        print("紫微合参｜",source,key,"同栏数 / 36 和全同例数 / 12",result)


def check_swaps():
    swaps = read("swap",120)
    assert Counter(r["原位数"] for r in swaps) == {"0":44,"1":45,"2":20,"3":10,"5":1}
    wrong = [r for r in swaps if r["原位数"]=="0"]
    assert all(r["换工交集"]=="1" for r in swaps)
    assert [r["婚育交集"] for r in swaps if r["原位数"]=="5"] == ["3"]
    assert sum(int(r["婚育交集"])>=3 for r in wrong) == 19
    print("盲派旁例｜婚育重合数不低于原配的完全错配 19 / 44")


def age(n,mother=False):
    q,r=divmod(n-1,12)
    return 502+40*mother+1000*(r+1)+10*q


orders=['乾兑离震巽坎艮坤','乾坎艮震巽离坤兑']
# 第二实现。只针对书中八运，先按时支合并出生四柱的两项加数。
BRANCH = '子丑寅卯辰巳午未申酉戌亥'
OFFSETS = [(1324,30),(1321,33),(1321,34),(1363,30),(1405,33),(1395,40),
           (1437,30),(1363,34),(1380,28),(1338,35),(1279,33),(1366,31)]
TRI = '坤震坎兑艮离巽乾'
ELEMENT = '金火水木水金 土木金土木金 土木火土木火 土火水土火水 土水火土水火 土火木土火木 土金木土金木 金水火木金水'.split()
TONE = ('羽宫商羽角徵 徵商宫羽角宫 角羽宫商宫羽 角角羽商角羽 宫商徵徵角羽 商角徵商宫羽 徵角羽羽宫商 羽羽角徵商宫 '
        '徵角羽角羽徵 宫商徵角羽羽 商徵角宫商羽 羽宫商徵角商 商徵角羽徵角 羽宫商徵角角 宫商羽商宫羽 宫角羽宫商徵').split()
PHASE = ['月月星辰日 日星辰月辰 辰日辰月星 星辰月日月 辰月日星辰'.split(),
         '火火土石水 水土石火石 石水石火土 土石火水火 石火水土石'.split()]
CHARS = '丁酉丙申乙未甲午癸巳壬辰辛卯庚寅'


def replay(order, fixed, hour, f, m):
    u,v = OFFSETS[BRANCH.index(hour)]
    upper,lower = order[(age(f)+u-1)%8],order[(age(m,True)+v-1)%8]
    # 列表从初爻到上爻。每六字之后翻动一爻。
    lines = [(TRI.index(tri)>>bit)&1 for tri in [lower,upper] for bit in range(3)]
    start = (14-orders[0].index(upper)-orders[0].index(lower)+3744-1)%6
    for j,char in enumerate(CHARS):
        group,offset = divmod(j,6)
        if group and not offset:
            lines[(start+group-1)%6] ^= 1
        pos = (start+group+offset)%6
        tri = sum(x*(1<<k) for k,x in enumerate(lines[:3] if pos<3 else lines[3:]))
        element = ELEMENT[tri][pos]
        tone = TONE[j][(start+offset)%6 if fixed=='1' else pos]
        phase = PHASE[j%2]['宫商角徵羽'.index(tone)]['金木水火土'.index(element)]
        index = (BRANCH if j%2 else '甲乙丙丁戊己庚辛壬癸').index(char)+1
        yield 1000*index + (80 if j%2 else 70) + (105 if phase in '日星水土' else 101)



def check_routes():
    for mother in (True,False):
        for n in range(13,49):
            assert age(n,mother)%8==(502+2*((n-1)//12))%8
    assert age(35)==11522 and age(47)==11532 and age(20,True)==8552
    routes=read('routes',64)
    grid=read('grid',432)
    for (order,fixed),expected,changes in zip(product(orders,'01'),[(8,8,8),(16,16,15),(0,8,13),(1,3,10)],[6.968,6.958,6.676,6.750]):
        def selected(r):
            return r['序']==order and r['固定']==fixed
        rows=list(filter(selected,routes))
        assert sorted(int(r['步']) for r in rows)==list(range(1,17))
        result=total(rows,'音同'),total(rows,'象同'),sum(r['算号']==r['例号'] for r in rows)
        assert result==expected
        block=list(filter(selected,grid))
        hours={r['时'] for r in block}
        assert len(block)==108 and len(hours)==12
        dist=Counter()
        for h in hours:
            vectors={(r['父档'],r['母档']):[r[k] for k in '丁酉丙申乙未甲午癸巳壬辰辛卯庚寅'] for r in block if r['时']==h}
            assert set(vectors)==set(product('123',repeat=2))
            for x,y in permutations(vectors.values(),2):
                dist[sum(a!=b for a,b in zip(x,y))]+=144
        # 同档每原组合可换143次。跨档每目标档有1种同余、143种异余。
        same=len(block)*144*143
        other=sum(dist.values())
        assert (same,other,143*other)==(2223936,124416,17791488)
        assert same+144*other==12*1296*1295
        avg=sum(k*v for k,v in dist.items())/other
        assert round(avg,3)==changes
        if (order,fixed)==(orders[0],'1'):
            assert dist[0]==576
            modal = [Counter(r[k] for r in block) for k in '丁酉丙申乙未甲午癸巳壬辰辛卯庚寅']
            assert all(len(counter)==2 for counter in modal)
            assert sum(max(counter.values()) for counter in modal)==1137
        print(order,'固定' if fixed=='1' else '随动','音象号/16',result,'同档替换',same,'跨档平均改号',round(avg,5))


    for row in grid:
        actual = list(replay(row['序'],row['固定'],row['时'][1],12*int(row['父档'])+1,12*int(row['母档'])+1))
        assert actual==[int(row[ch]) for ch in CHARS]
    assert [next(replay(orders[0],'1','酉',n,20)) for n in (35,47)]==[4175,4171]
    print('邵子大运｜第二实现逐位一致',len(grid)*len(CHARS))


def ref_table(name):
    with (DATA.parent / 'references' / name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


def dog_glyphs():
    rows = ref_table('glyphs.csv')
    glyphs = {(r['号'],r['库']):r['保留犬字的双生肖'] for r in rows}
    assert len(glyphs)==len(rows)==46
    return glyphs


def check_collation():
    """对照读法与题号，按已经校读的逐段计数复算。"""
    normalized = {r['号']:r for r in read('parents',144)}
    glyphs = dog_glyphs()
    assert Counter(lib for (_,lib) in glyphs) == {'甲':2,'乙':21,'丙':23}
    for r in ref_table('glyphs.csv'):
        n,lib = r['号'],r['库']
        raw = glyphs[n,lib]
        assert len(raw)==2 and '犬' in raw and '狗' not in raw
        assert raw.replace('犬','狗')==r['统计双生肖']==normalized[n][lib]
    assert glyphs['10204','丙']=='鸡犬' and ('10204','甲') not in glyphs
    assert normalized['10204']['乙']=='贵人·狗'
    print('犬字校勘｜甲、乙、丙', *(sum(k[1]==lib for k in glyphs) for lib in LIBS))

    ages = ref_table('ages.csv')
    assert len(ages)==4 and {r['条号'] for r in ages}=={'2646','2648','4879','7858'}
    for r in ages:
        assert int(r['条号'])-2==int(r['借用号'])
        assert all(re.fullmatch(r'[0-9]+(?:、[0-9]+)?',r[k]) for k in ('甲原','甲移','乙首'))
        assert (r['甲移']==r['乙首'])==(r['条号']!='2646')
    assert next(r['甲原'] for r in ages if r['条号']=='2646') == next(r['甲移'] for r in ages if r['条号']=='2648')
    records = ref_table('runs.csv')
    assert len(records)==112
    stats=[]
    for source in ('甲原','甲移'):
        group = [r for r in records if r['库']==source]
        assert len(group)==56
        seen=set()
        for r in group:
            lo,hi,size,start,end,count = (int(r[k]) for k in '起号 止号 长度 始龄 末龄 不同正文'.split())
            assert 1001<=lo<hi<=13000 and 4<=size and hi-lo==10*(size-1)
            assert 1<=count<=size and 1<=start<=end<=120 and end-start+1>=size
            span=set(range(lo,hi+1,10))
            assert seen.isdisjoint(span)
            seen.update(span)
        stats.append(sum(r['不同正文']=='1' for r in group))
    assert stats==[11,45]
    print('年龄试排｜段内正文全同（各 56 段）',*stats)


def han(text):
    return re.sub(r'[^\u4e00-\u9fff]', '', text)


def fingerprint(text):
    return hashlib.sha256(han(text).encode('utf-8')).hexdigest()


def check_references():
    src = ref_table('sources.csv')
    md = (DATA.parent / 'README.md').read_text(encoding='utf-8-sig')
    urls = set(re.findall(r'\]\((https://[^)\s]+)\)', md))
    assert [r['编号'] for r in src] == [f'S{i:02d}' for i in range(1,25)]
    assert {r['引用网址'] for r in src} == urls and len(urls) == 24
    for r in src:
        assert r['题名或检索名'] and r['原链接失效后的查法'] and r['定位线索']
        if r['Git提交']:
            assert re.fullmatch(r'[0-9a-f]{40}', r['Git提交']) and r['Git提交'] in r['引用网址']
        if r['Wayback快照记录']:
            snap = re.fullmatch(r'https://web\.archive\.org/web/(\d{14})/(https?://.+)', r['Wayback快照记录'])
            assert snap, r['编号']
            def key(url):
                u = urlsplit(url)
                assert u.scheme in ('http', 'https') and u.port in (None, 80, 443)
                assert not u.username and not u.password
                return (u.hostname, unquote(u.path), u.query)
            targets = [r['引用网址'], r['原站备用入口']]
            assert key(snap[2]) in {key(u) for u in targets if u}, r['编号']
    assert sum(bool(r['Git提交']) for r in src) == 4
    count = sum(bool(r['Wayback快照记录']) for r in src)
    checked = sum(r['存档查询说明'].startswith('已回读') for r in src)
    assert f'{count} 项有快照，其中 {checked} 项已回读' in md
    assert all(r['Wayback快照记录'] for r in src if r['存档查询说明'].startswith('已回读'))
    assert all(r['存档查询说明'].startswith('已回读') for r in src if r['编号'] in ('S05','S24'))
    print('网页存档｜有记录', count, '已回读', checked)
    quotes = ref_table('lines.csv')
    assert len(quotes) == len({r['SHA256'] for r in quotes}) == 18
    assert all(r['来源'] == 'S05' and re.fullmatch(r'[0-9a-f]{64}', r['SHA256']) for r in quotes)
    assert quotes[1]['SHA256'] == fingerprint('暖日融融，流光迅速。')
    for group, count in zip(read('steps',4), (6,4,4,4)):
        items = [r for r in quotes if r['段落']==group['组']]
        assert [int(r['段内次序']) for r in items]==list(range(1,count+1))
        assert '/'.join(r['甲库唯一号'] for r in items if r['甲库唯一号']) == group['号列']
    print('来源目录｜正文 24 个网址逐项对应，旧帖 18 句中 16 个唯一号与号列相合')


def find_quote(text):
    for row in ref_table('lines.csv'):
        if fingerprint(text) == row['SHA256']:
            print('S05', row['段落'], '第' + row['段内次序'] + '句',
                  '甲库 ' + row['甲库唯一号'] if row['甲库唯一号'] else row['对读说明'])
            return
    print('这句与 S05 所记 18 句都不完全相同。请核对繁简、异体字及分句。')
    raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--quote", metavar="原句", help="离线比对《大運流年篇》中的一句话，保留原字形")
    options.add_argument("--parents", nargs=2, choices=list(ANIMALS),
                        metavar=("父肖", "母肖"), help="只查父母表，例如 牛 龙")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("请勿用 -O 或 -OO 关闭断言")
    if args.quote is not None:
        find_quote(args.quote)
        return
    if args.parents:
        show_pair(*args.parents)
        return
    check_parents()
    check_editions()
    check_steps()
    check_stages()
    check_swaps()
    check_routes()
    check_references()
    check_collation()
    print("PASS · 8 张派生表、3 张校勘表、来源目录与旧帖句序复核通过")


if __name__ == "__main__":
    main()
