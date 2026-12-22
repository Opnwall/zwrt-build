#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将默认主题从 Design 切换为 MaoFan，并移除 design 主题包。
移植自本地主仓 replay-next.py 的步骤 10/11/12/14，改为作用于已 clone 的源码树。
用法: python3 set_theme_maofan.py <ZWRT源码根目录>
"""
import os, re, sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'

def read(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f:
        return f.read()

def write(p, s):
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write(s)

def sub_once(p, old, new, tag):
    if not os.path.exists(os.path.join(ROOT, p)):
        print(f"  {tag}: 文件不存在, 跳过")
        return
    s = read(p)
    if new in s:
        print(f"  {tag}: 已应用, 跳过")
        return
    if old not in s:
        print(f"  {tag}: 锚点未找到, 跳过(可能上游已变)")
        return
    write(p, s.replace(old, new, 1))
    print(f"  {tag}: 已应用")

# 1. pon-onus.mk: 默认包集去 luci-theme-design，加猫饭主题包
print("[1] pon-onus.mk 默认包集")
sub_once('target/linux/zte/image/pon-onus.mk',
         'luci-base luci-mod-admin-full luci-app-firewall luci-theme-bootstrap luci-theme-design \\\n',
         'luci-base luci-mod-admin-full luci-app-firewall luci-theme-bootstrap \\\n'
         '\tmaofan-data luci-app-maofan luci-theme-maofan maofan-stun luci-app-maofan-home-revisions \\\n',
         'pon-onus.mk 去 design 加猫饭')

# 2. routers.mk: 默认包集去 luci-theme-design，加猫饭主题包
print("[2] routers.mk 默认包集")
sub_once('target/linux/zte/image/routers.mk',
         'luci-base luci-mod-admin-full luci-app-firewall luci-theme-bootstrap luci-theme-design \\\n',
         'luci-base luci-mod-admin-full luci-app-firewall luci-theme-bootstrap \\\n'
         '\tmaofan-data luci-app-maofan luci-theme-maofan maofan-stun luci-app-maofan-home-revisions \\\n',
         'routers.mk 去 design 加猫饭')

# 3. 99-zx279133-theme: design-v1 -> maofan-v1
print("[3] 99-zx279133-theme 默认主题脚本")
p = 'target/linux/zte/zx279133/base-files/etc/uci-defaults/99-zx279133-theme'
if os.path.exists(os.path.join(ROOT, p)):
    s = read(p)
    if 'maofan-v1' in s:
        print("  已应用, 跳过")
    else:
        reps = [
            ('# Fresh installs use Design. Migrate the previous board-default Bootstrap once,',
             '# Fresh installs use MaoFan. Migrate the previous board-default Argon once,'),
            ('[ "$marker" = design-v1 ] && exit 0', '[ "$marker" = maofan-v1 ] && exit 0'),
            ('uci -q get luci.themes.Design >/dev/null || exit 0', 'uci -q get luci.themes.Maofan >/dev/null || exit 0'),
            ('\tuci -q set luci.main.mediaurlbase=/luci-static/design', '\tuci -q set luci.main.mediaurlbase=/luci-static/maofan'),
            ('uci -q set luci.main.zx279133_theme=design-v1', 'uci -q set luci.main.zx279133_theme=maofan-v1'),
        ]
        for old, new in reps:
            if old in s:
                s = s.replace(old, new)
            else:
                print(f"  锚点未找到(可忽略): {old[:40]}")
        # 迁移条件补 argon-v1
        old_cond = 'if [ -z "$marker" ] || { [ "$marker" = 1 ] && [ "$current" = /luci-static/bootstrap ]; }; then'
        new_cond = 'if [ -z "$marker" ] || [ "$marker" = argon-v1 ] || \\\n   { [ "$marker" = 1 ] && [ "$current" = /luci-static/bootstrap ]; }; then'
        if old_cond in s:
            s = s.replace(old_cond, new_cond)
        write(p, s)
        print("  已改为 maofan-v1")
else:
    print("  脚本不存在, 跳过")

# 4. luci config mediaurlbase -> maofan（feeds 更新后才存在）
print("[4] luci-base config 默认主题")
p = 'feeds/luci/modules/luci-base/root/etc/config/luci'
if os.path.exists(os.path.join(ROOT, p)):
    sub_once(p, '\toption mediaurlbase /luci-static/bootstrap',
             '\toption mediaurlbase /luci-static/maofan', 'luci mediaurlbase')
else:
    print("  luci config 不存在, 跳过")

# 5. header.ut 缓存标记（猫饭 1.3.2 主页修订依赖）
print("[5] header.ut 缓存标记")
p = 'feeds/luci/modules/luci-base/ucode/template/header.ut'
fp = os.path.join(ROOT, p)
if os.path.exists(fp):
    with open(fp, 'rb') as f:
        raw = f.read()
    # ucode 预编译字节码含 ESC 字节，文本改写会破坏模板导致 LuCI 500
    if b'\x1b' in raw:
        print("  预编译 ucode 字节码模板，跳过（JS 由 home-revisions 安装脚本替换）")
    else:
        s = raw.decode('utf-8')
        if 'maofan-home-revisions-132' in s:
            print("  已应用, 跳过")
        else:
            s = re.sub(r'-maofan-home-revisions-(100|101|120|130)', '', s)
            m = re.search(r'(luci\.js\?v=[^"<]+)', s)
            if m:
                s = s[:m.end(1)] + '-maofan-home-revisions-132' + s[m.end(1):]
                write(p, s)
                print("  已加 -maofan-home-revisions-132")
            else:
                print("  未找到 luci.js?v= 锚点, 跳过")
else:
    print("  header.ut 不存在, 跳过")

print("\n主题切换完成: design -> maofan")
