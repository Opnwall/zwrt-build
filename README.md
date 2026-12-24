# ZWRT 自动编译固件（6 设备）

基于 [fxfall/ZWRT `next` 分支](https://github.com/fxfall/ZWRT) + [Issue #269 教程](https://github.com/fxfall/ZWRT/issues/269) 的 GitHub Actions 自动编译仓库。

## 设备

| 设备 | 配置文件 | 设备符号 |
| --- | --- | --- |
| SG350H | `configs/star_sg350h.config` | `star_sg350h` |
| F7005MV3 | `configs/zte_f7005mv3.config` | `zte_f7005mv3` |
| G7615AV5 | `configs/zte_g7615av5.config` | `zte_g7615av5` |
| G7715V5 | `configs/zte_g7715v5.config` | `zte_g7715v5` |
| G7615V1 | `configs/zte_g7615.config` | `zte_g7615`（ZX279132 四核，MT7916 无线，电信 FTTR） |
| HX5-FM1Pro | `configs/zte_hx5_fm1pro.config` | `zte_hx5_fm1pro`（ZX279132 四核，MT7916 无线，移动 FTTR） |

## 固件内容

- **prism**：mihomo `v1.19.34-zxsec.5` + sing-box `v1.14.8-zxsec.2` 双核（均为 ZTE ZXSEC 硬件加速版），预置 metacubexd UI（161 文件，免联网）
- **easytier**：2.7.2（内置官方 v2.7.2 aarch64 二进制 `easytier-core` / `easytier-cli` / `easytier-web-embed` + init 修复）
- **猫饭主题**：每次开启自动编译时从 [huladabang/luci-theme-maofan](https://github.com/huladabang/luci-theme-maofan) 拉取**最新 Release**，解包其官方 ipk（`luci-app-maofan` / `luci-theme-maofan` / `maofan-data`）与 `maofan-stun-linux-arm64`；**不再集成本地主题源码与主页修订补丁**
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
│   ├── install_maofan_release.py     # 每次编译拉取猫饭最新 Release 并解包为 OpenWrt 包
│   ├── set_theme_maofan.py           # 默认主题 design -> maofan，移除 design 包
│   └── sort_menus.py                 # 四大菜单按中文名少到多排序
├── package/                          # 第三方定制包（编译前覆盖进 ZWRT 源码树）
│   ├── custom/
│   │   ├── luci-app-easytier/        # easytier 2.7.2（内置官方二进制）+ init 修复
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

工作流配置为**每天 00:00（北京时间）自动编译**（cron `0 16 * * *`，UTC），会自动同步 `fxfall/ZWRT@next` 最新代码。**Releases 只保留最近 3 次编译成果**，更早的会自动清理。

## 刷机前校验

```sh
sha256sum -c SHA256_MANIFEST.txt
```

## 说明

- 本仓库只放配置与定制包，**不含 ZWRT 主仓源码**；每次编译由 Actions 现拉 `next` 分支。
- 没有同步主仓的本地 replay 修改（菜单排序、hostname、dropbear 等）——固件功能以插件清单为准。
- 不额外打 mac80211 源码补丁：上游 `build/420-linux-7.3-compat.patch` 已包含 Linux 7.3 下 `trace.h` 的 `strscpy_pad` 修复（早期针对 backports-6.18.55 的本地 `999-mac80211-trace-string.patch` 在 6.18.67 上会冲突，已移除）。
- G7615V1 使用上游 `zte_g7615` 设备定义（`target/linux/zte/image/pon-onus.mk`，ZX279132 四核方案），HX5-FM1Pro 使用上游 `zte_hx5_fm1pro`（`image/boards/community/zte_hx5_fm1pro.mk`，同为 ZX279132 四核、Wi-Fi 6 MT7916），两者无线包由 `DEVICE_PACKAGES` 自带。产物收集用精确匹配，避免 `zte_g7615` 与 `zte_g7615av5` 混淆；这两台 ZX279132 机型的固件文件名中的 `zx279133` 会改写为 `zx279132`（其他设备保持 133）。
- HX5-FM1Pro 是中移 FTTR 主光猫，原厂引导验签无法直接启动 ZWRT FIT，需配合 BootWeb 或第三方引导器；上游标注为「部分可用」（10G-EPON 冷启、Wi-Fi 供电控制已验证）。刷机前请阅读上游 `docs/flashing/README.md`。
- 猫饭主题在 `Clone fxfall/ZWRT (next)` 之后由 `scripts/install_maofan_release.py` 自动从上游最新 Release 生成 `package/maofan/` 四包；主题切换与菜单定制在 `Update & install feeds` 之后由 `scripts/` 下两个脚本自动完成：去 design/design-config、默认 maofan、mediaurlbase，以及按中文名（取自各包 `po/zh_Hans`）字数对状态/系统/服务/网络二级菜单重排 order（系统菜单下「LED 配置」强制排到「计划任务」之后）。
- ⚠️ **不要在 prism 界面点「更新内核」**：会拉官方 release 覆盖掉内置 ZXSEC 版，丢失 ZX279133 硬件加密加速。
