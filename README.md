# ZWRT 自动编译固件（6 设备）

基于 [fxfall/ZWRT `next` 分支](https://github.com/fxfall/ZWRT) + [Issue #269 教程](https://github.com/fxfall/ZWRT/issues/269) 的 GitHub Actions 自动编译仓库。

## 设备

| 设备 | 配置文件 | DEVICE 符号 |
| --- | --- | --- |
| SG350H | `configs/star_sg350h.config` | `star_sg350h` |
| F7005MV3 | `configs/zte_f7005mv3.config` | `zte_f7005mv3` |
| G7615AV5 | `configs/zte_g7615av5.config` | `zte_g7615av5` |
| G7715V5 | `configs/zte_g7715v5.config` | `zte_g7715v5` |
| G7615V1 | `configs/zte_g7615.config` | `zte_g7615`（ZX279132 四核，MT7916 无线，电信 FTTR） |
| HX5-FM1Pro | `configs/zte_hx5_fm1pro.config` | `zte_hx5_fm1pro`（ZX279132 四核，MT7916 无线，移动 FTTR，仅 prod-single-104 双 UBI） |

## 固件内容（对齐本地 20261215 配置）

- **prism**：mihomo `v1.19.34-zxsec.5` + sing-box `v1.14.8-zxsec.2` 双核（均为 ZTE ZXSEC 硬件加速版），预置 metacubexd UI（161 文件，免联网）
- **easytier**：2.7.1（版本锁定 + init 修复）
- **猫饭主题**：1.3.2（上游 v1.3.2 `b462e42b` 原版 + `luci-app-maofan-home-revisions` 1.3.2 修订包：OUI 厂商图标、系统日志快捷入口兜底、存储兜底、52 SVG OUI）
- **ACME**：含 DNS-01 / Cloudflare 泛域名 + 中文语言包（`luci-i18n-acme-zh-cn`）
- **DDNS**：含 Cloudflare API v4 + 中文语言包（`luci-i18n-ddns-zh-cn`）
- **ZTE NPU 硬件 SQM v5**：`luci-app-zte-sqm` 2.2.0 + `sqm-npu-policy`（上游 `package/zte/` 自带）
- **在线主机卡片**：`luci-app-online-hosts` 1.0.2（LuCI 概览页在线主机卡片，本地定制包）
- **ZMesh 跨平台组网**：`luci-app-zmesh` + `zmeshd` + `zmesh-ctl` + 中文语言包（EasyMesh / FTTR / 漫游协同的 Mesh 主控中心）
- **CPU 调频**：`cpufreq` + `luci-app-cpufreq` + 中文语言包（Cortex-A53 动态调频）
- **UPnP**：含中文语言包（`luci-i18n-upnp-zh-cn`）、**luci-compat**
- **默认主题 Maofan**：已从默认包集移除 `luci-theme-design`（含其 Design Config 配置页），新装/升级默认进猫饭主题
- **菜单排序**：状态/系统/服务/网络四个菜单下的二级项，按中文显示名的字数从少到多排列

## 目录结构

```
.
├── configs/                          # 6 个设备的 .config
├── scripts/                          # 编译时定制脚本
│   ├── set_theme_maofan.py           # 默认主题 design -> maofan，移除 design 包
│   └── sort_menus.py                 # 四大菜单按中文名少到多排序
├── package/                          # 第三方定制包（编译前覆盖进 ZWRT 源码树）
│   ├── maofan/                       # 猫饭主题 1.3.2 四包（上游原版）
│   ├── custom/
│   │   ├── luci-app-easytier/        # easytier 2.7.1 + init 修复
│   │   ├── luci-app-maofan-home-revisions/  # 1.3.2 主页修订（OUI 图标 / 日志 / 存储兜底）
│   │   └── luci-app-online-hosts/    # 在线主机卡片 1.0.2
│   └── fxfall/luci-app-prism/        # prism 整包（内核二进制 + UI + Makefile）
├── .github/workflows/build-zwrt.yml  # matrix 编译工作流
```

## 如何编译

1. 打开本仓库 **Actions** → 左侧选择 **Build ZWRT Firmware (6 devices)** → **Run workflow**。
   - `enable_ccache`：首次建缓存约 45–90 分钟，之后通常 15–25 分钟。
   - `publish_release`：是否发布到 Releases。
2. 工作流用 `matrix` **并行编译 6 台设备**，每台独立 ccache 缓存。
3. 编译完成后到 **Releases** 下载对应设备的固件，每个设备目录内含 `SHA256_MANIFEST.txt`。

工作流也配置了**每天 02:00（北京时间）自动编译**（cron `0 18 * * *`，UTC），会自动同步 `fxfall/ZWRT@next` 最新代码。**Releases 只保留最近 3 次编译成果**，更早的会自动清理。

## 刷机前校验

```sh
sha256sum -c SHA256_MANIFEST.txt
```

## 说明

- 本仓库只放配置与定制包，**不含 ZWRT 主仓源码**；每次编译由 Actions 现拉 `next` 分支。
- 没有同步主仓的本地 replay 修改（菜单排序、hostname、dropbear 等）——固件功能以插件清单为准。
- 不额外打 mac80211 源码补丁：上游 `build/420-linux-7.3-compat.patch` 已包含 Linux 7.3 下 `trace.h` 的 `strscpy_pad` 修复（早期针对 backports-6.18.55 的本地 `999-mac80211-trace-string.patch` 在 6.18.67 上会冲突，已移除）。
- G7615V1 使用上游 `zte_g7615` 定义。HX5-FM1Pro 保留独立的机型标识、无线供电和校准配置，仅在该机型的 Actions 任务中应用 [prod-single-104 补丁](patches/hx5/prod-single-104.patch)。
- **HX5-FM1Pro 仅适用于已采用 prod-single-104 的设备**。使用兼容 R3 的 LuCI 升级时必须勾选「保留配置」。原厂和 40 MiB 内核单 UBI 布局不能直接使用。详见 [HX5 升级与校验说明](patches/hx5/README.md)。
- G7615V1 和 HX5-FM1Pro 的发布文件名使用 `zx279132`，其他机型保持 `zx279133`。
- 主题与菜单定制在 `Update & install feeds` 之后由 `scripts/` 下两个脚本自动完成：移植自本地主仓 replay 的主题切换（去 design/design-config、默认 maofan、mediaurlbase、缓存标记 -132），以及按中文名（取自各包 `po/zh_Hans`）字数对状态/系统/服务/网络二级菜单重排 order（系统菜单下「LED 配置」强制排到「计划任务」之后）。
- ⚠️ **不要在 prism 界面点「更新内核」**：会拉官方 release 覆盖掉内置 ZXSEC 版，丢失 ZX279133 硬件加密加速。
