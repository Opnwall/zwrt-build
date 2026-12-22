# HX5-FM1Pro 的 prod-single-104 升级包

仅适用于下表布局的 `zte,hx5-fm1pro`。本补丁不安装引导器、不迁移分区。原厂系统、上游 40 MiB 内核单 UBI 布局和未适配的旧版升级脚本均不支持直接升级。文件名相同也不能混刷。

| 区域 | 起始位置（MiB） | 大小（MiB） | 保留配置升级 |
|---|---:|---:|---|
| 引导、参数及无线校准 | 0 | 13 | 保留 |
| mtd5 kernel | 13 | 12 | 写入 HX5 FIT |
| mtd6 bootmeta | 25 | 1 | 只读 |
| mtd7 rootfs | 26 | 104 | 写入单卷 UBI，内含 SquashFS |
| mtd8 rootfs_data | 130 | 125 | 原位保留独立配置卷 |
| BBT 预留 | 255 | 1 | 保留 |

## 双频漫游默认值

首次启动时，`99-zz-hx5-roaming` 只处理 HX5-FM1Pro 的 `default_radio0` 和 `default_radio1` 主 AP。两个频段默认开启 802.11k 邻居报告、信标报告和 802.11v BSS Transition，关闭 802.11r 快速切换。ZMesh 的 11r 从自动模式改为关闭，避免后续同步又启用 FT。

保留配置升级时只补齐缺失项，已有的显式开关优先。脚本不修改 SSID、密码、信道或访客网络，也不主动重载无线。双频互为漫游候选还需要匹配的 SSID、安全设置和可用的邻居信息。实际切换由客户端决定。

可用 `ubus call luci.zmesh get_roam_status` 查看漫游策略，用 `ubus call hostapd.phy0-ap0 rrm_nr_list` 和 `ubus call hostapd.phy1-ap0 rrm_nr_list` 核对两侧邻居表。

## 通过 LuCI 升级

1. 先将配置和插件私有数据备份到电脑。核对设备型号、分区以及 `/overlay` 挂载，确认有可用的恢复固件。跨 LEDE 和 ZWRT 升级时，旧配置层中的程序、库和脚本可能覆盖新版文件，插件兼容性需单独确认。
2. 在本次发布的 HX5 目录中核对 `SHA256_MANIFEST.txt`，选用 HX5 的 `squashfs-sysupgrade.bin`。可先将文件传到设备的 /tmp/firmware.bin 并运行 `sysupgrade -T /tmp/firmware.bin`。该测试不会演练实际写入和重启。
3. 在 LuCI「系统 → 备份与更新」上传同一个文件，勾选「保留设置并继续使用当前配置」。校验失败时停止，不要强制升级。首次升级由当前系统的脚本执行，新包内的脚本在升级后才生效。
4. 重启后核对系统版本、网络和无线设置、插件及日志。用 `cat /proc/mtd`、`ubinfo -a`、`mount` 确认 mtd7 对应 ubi0，mtd8 对应 ubi1 且 rootfs_data 挂载在 /overlay。

## 构建与校验

Actions 只对 HX5 矩阵任务的独立源码树应用补丁。保留 HX5 设备树的硬件节点和驱动，使用上游双 UBI 镜像模板。CONTROL 中包含布局、内核和根文件系统的 SHA256。新脚本在擦除前检查机型、布局、配置卷和备份，保留配置时跳过重建配置卷。不要将补丁直接应用到多机型共用的源码树。

在构建仓库根目录执行以下命令。zwrt 为干净的 fxfall/ZWRT next 检出目录。校验依赖 Python 3、device-tree-compiler、u-boot-tools 和 squashfs-tools。

```sh
git -C zwrt apply --check ../patches/hx5/prod-single-104.patch
git -C zwrt apply ../patches/hx5/prod-single-104.patch
# 按工作流完成配置和编译后
python3 patches/hx5/verify.py zwrt/bin/targets/zte/zx279133/*-zte_hx5_fm1pro-squashfs-sysupgrade.bin
```

上游修改导致补丁冲突或产物校验失败时，HX5 任务会停止，不回退到上游默认布局。离线检查覆盖升级包、FIT、设备树、UBI 和关键脚本，不能证明设备已成功冷启动。
