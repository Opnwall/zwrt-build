#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
按中文显示名的字数，对每个一级菜单(状态/系统/服务/网络)下的二级菜单项重排 order。
- 中文名来自 feeds/luci 各包 po/zh_Hans/*.po（ ImmortalWrt 中文语言包）
- 字数 = 中文字符个数；纯英文项排在有中文的项之后，再按英文长度排
- 跨所有 menu.d/*.json 收集二级项，按字数升序统一分配 order，再回写各文件
- 只改 4 个一级菜单下的二级项 (admin/<top>/<name>)，不动三级及以下
- 特例：系统菜单下「LED 配置」强制排在「计划任务」之后（不随字数升序）
"""
import json, glob, re, os, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
TOPS = ('status', 'system', 'network', 'services')

# 定制包 / 未在 po 里的标题补充映射（来自已安装中文包与实际界面截图）
EXTRA = {
    'Prism': 'Prism',
}

def load_translations():
    trans = {}
    patterns = [
        os.path.join(ROOT, 'feeds/luci/**/po/zh_Hans/*.po'),
        os.path.join(ROOT, 'feeds/luci/**/po/zh-cn/*.po'),
        os.path.join(ROOT, 'package/**/po/zh_Hans/*.po'),
        os.path.join(ROOT, 'package/**/i18n/zh_Hans/*.po'),
    ]
    files = []
    for p in patterns:
        files.extend(glob.glob(p, recursive=True))
    for f in files:
        try:
            s = open(f, encoding='utf-8', errors='ignore').read()
        except OSError:
            continue
        for m in re.finditer(r'msgid "(.*?)"\s*\nmsgstr "(.*?)"', s, re.S):
            k, v = m.group(1), m.group(2)
            if k and v and '\\n' not in k and 'msgstr ""' not in m.group(0):
                trans.setdefault(k, v)
    trans.update({k: v for k, v in EXTRA.items() if k not in trans})
    return trans

def char_len(name):
    cn = len(re.findall(r'[\u4e00-\u9fff]', name))
    if cn:
        return (0, cn)
    # 纯英文/无中文：排在中文之后，按可见字符长度
    return (1, len(name))

def main():
    trans = load_translations()
    # 收集: key -> {title, file, order}
    entries = []
    for f in glob.glob(os.path.join(ROOT, 'feeds/luci/**/menu.d/*.json'), recursive=True):
        try:
            s = open(f, encoding='utf-8').read()
            d = json.loads(s)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        for key, val in d.items():
            parts = key.split('/')
            if len(parts) == 3 and parts[0] == 'admin' and parts[1] in TOPS \
               and isinstance(val, dict) and val.get('title'):
                entries.append({'key': key, 'title': val['title'], 'file': f})

    # 按一级菜单分组，按字数升序排序
    by_top = {t: [] for t in TOPS}
    for e in entries:
        top = e['key'].split('/')[1]
        name = trans.get(e['title'], e['title'])
        e['name'] = name
        e['sortkey'] = char_len(name)
        by_top[top].append(e)

    total_changed = 0
    for top in TOPS:
        items = sorted(by_top[top], key=lambda e: (e['sortkey'], e['name'].lower(), e['key']))
        # 特例：系统菜单下「LED 配置」(admin/system/leds) 强制排到「计划任务」
        # (admin/system/crontab) 之后。字数升序下 LED(2字) 会排在计划任务(4字)之前，
        # 这里把它从原位置移到计划任务紧后面，其余项保持字数升序。
        if top == 'system':
            led = next((e for e in items if e['key'] == 'admin/system/leds'), None)
            cron = next((e for e in items if e['key'] == 'admin/system/crontab'), None)
            if led and cron:
                items.remove(led)
                items.insert(items.index(cron) + 1, led)
        if not items:
            continue
        # 用连续 order：1,2,3...（同一 top 跨文件统一）
        assign = {}
        for i, e in enumerate(items, 1):
            assign[(e['file'], e['key'])] = i
        # 按文件聚合后回写
        files = {}
        for e in items:
            files.setdefault(e['file'], []).append(e)
        for f, es in files.items():
            try:
                s = open(f, encoding='utf-8').read()
            except OSError:
                continue
            orig = s
            for e in es:
                new = assign[(f, e['key'])]
                # 精确定位该 key 块内的 "order": 数字
                pat = re.compile(r'("' + re.escape(e['key']) + r'"\s*:\s*\{)(.*?)("order"\s*:\s*)(\d+)', re.S)
                m = pat.search(s)
                if not m:
                    continue
                if int(m.group(4)) == new:
                    continue
                s = s[:m.start(4)] + str(new) + s[m.end(4):]
            if s != orig:
                open(f, 'w', encoding='utf-8').write(s)
                total_changed += 1
        print(f"[{top}] 已按中文字数重排 {len(items)} 项")
        for i, e in enumerate(items, 1):
            mark = f"{e['sortkey'][1]}字" if e['sortkey'][0] == 0 else "英文"
            print(f"  {i:>2}. {e['name']} ({mark})")

    print(f"\n共回写 {total_changed} 个菜单文件")

if __name__ == '__main__':
    main()
