# HX5-FM1Pro

## 双频漫游默认值

首次启动时，`99-zz-hx5-roaming` 只处理 HX5-FM1Pro 的 `default_radio0` 和 `default_radio1` 主 AP。两个频段默认开启 802.11k 邻居报告、信标报告和 802.11v BSS Transition，关闭 802.11r 快速切换。ZMesh 的 11r 从自动模式改为关闭，避免后续同步又启用 FT。

保留配置升级时只补齐缺失项，已有的显式开关优先。脚本不修改 SSID、密码、信道或访客网络，也不主动重载无线。双频互为漫游候选还需要匹配的 SSID、安全设置和可用的邻居信息。实际切换由客户端决定。

可用 `ubus call luci.zmesh get_roam_status` 查看漫游策略，用 `ubus call hostapd.phy0-ap0 rrm_nr_list` 和 `ubus call hostapd.phy1-ap0 rrm_nr_list` 核对两侧邻居表。
