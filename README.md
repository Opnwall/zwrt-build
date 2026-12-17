# ZWRT 自动编译固件（4 设备）

基于 [fxfall/ZWRT `next` 分支](https://github.com/fxfall/ZWRT) + [Issue #269 教程](https://github.com/fxfall/ZWRT/issues/269) 的 GitHub Actions 自动编译仓库。

## 设备

| 设备 | 配置文件 | DEVICE 符号 |
| --- | --- | --- |
| SG350H | `configs/star_sg350h.config` | `star_sg350h` |
| F7005MV3 | `configs/zte_f7005mv3.config` | `zte_f7005mv3` |
| G7615AV5 | `configs/zte_g7615av5.config` | `zte_g7615av5` |
| G7715V5 | `configs/zte_g7715v5.config` | `zte_g7715v5` |

## 固件内容（对齐本地 20261215 配置）

- **prism**：mihomo `v1.19.34-zxsec.5` + sing-box `v1.14.8-zxsec.2` 双核（均为 ZTE ZXSEC 硬件加速版），预置 metacubexd UI（161 文件，免联网）
- **easytier**：2.7.1（版本锁定 + init 修复）
- **猫饭主题**：1.3.0（上游 v1.3.0 + 本地烘焙 dashboard.js / overlays.js / snapshot.uc 修订、主页修订包、45 SVG OUI）
- **ACME**：含 DNS-01 / Cloudflare 泛域名
- **DDNS**：含 Cloudflare API v4
- **UPnP**、**luci-compat**
- 双主题：bootstrap（依赖保留）+ maofan（默认）

未打包：`zte-sqm`、`wireguard`、`dae`、`istore`、`lucky`、`flowproxy`、`online-hosts`。

## 目录结构

```
.
├── configs/                          # 4 个设备的 .config
├── package/                          # 第三方定制包（编译前覆盖进 ZWRT 源码树）
│   ├── maofan/                       # 猫饭主题 4 包（含烘焙 JS）
│   ├── custom/
│   │   ├── luci-app-easytier/        # easytier 2.7.1 + init 修复
│   │   └── luci-app-maofan-home-revisions/
│   └── fxfall/luci-app-prism/        # prism 整包（内核二进制 + UI + Makefile）
├── patches/mac80211/                 # Linux 7.3.8 编译必需补丁
├── .github/workflows/build-zwrt.yml  # matrix 编译工作流
```

## 如何编译

1. 打开本仓库 **Actions** → 左侧选择 **Build ZWRT Firmware (4 devices)** → **Run workflow**。
   - `enable_ccache`：首次建缓存约 45–90 分钟，之后通常 15–25 分钟。
   - `publish_release`：是否发布到 Releases。
2. 工作流用 `matrix` **并行编译 4 台设备**，每台独立 ccache 缓存。
3. 编译完成后到 **Releases** 下载对应设备的固件，每个设备目录内含 `SHA256_MANIFEST.txt`。

工作流也配置了**每周日 20:00（北京时间）自动编译**（cron `0 12 * * 0`），会自动同步 `fxfall/ZWRT@next` 最新代码。

## 刷机前校验

```sh
sha256sum -c SHA256_MANIFEST.txt
```

## 说明

- 本仓库只放配置与定制包，**不含 ZWRT 主仓源码**；每次编译由 Actions 现拉 `next` 分支。
- 没有同步主仓的本地 replay 修改（菜单排序、hostname、dropbear 等）——固件功能以插件清单为准。
- 唯一带入的源码补丁是 `patches/mac80211/999-mac80211-trace-string.patch`：这是 Linux 7.3.8 下编译 G7615AV5/G7715V5 无线驱动的必需修复，属编译兼容补丁而非功能定制。
- ⚠️ **不要在 prism 界面点「更新内核」**：会拉官方 release 覆盖掉内置 ZXSEC 版，丢失 ZX279133 硬件加密加速。
