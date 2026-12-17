#
# luci-app-online-hosts - online hosts card for LuCI overview page
#
# Packaging of the standalone plugin (upstream 1.0.2). The plugin's own
# payload lives in ./files and is installed verbatim; the overview card is
# also written to 40_dhcp.js so the replacement is present on first boot
# (package postinst cannot run during image assembly).
#
include $(TOPDIR)/rules.mk

PKG_NAME:=luci-app-online-hosts
PKG_VERSION:=1.0.2
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0

include $(INCLUDE_DIR)/package.mk

define Package/luci-app-online-hosts
  SECTION:=luci
  CATEGORY:=LuCI
  SUBMENU:=3. Applications
  TITLE:=LuCI online hosts card
  PKGARCH:=all
  DEPENDS:=+luci-base +luci-mod-status +rpcd +rpcd-mod-file +lua \
	+luci-lib-nixio +luci-lib-jsonc +ucode +ucode-mod-fs +ucode-mod-ubus
endef

define Package/luci-app-online-hosts/description
  Replaces the LuCI overview DHCP lease table with an online hosts card:
  brand icons, per-host rates and totals, static lease shortcuts and
  active LAN discovery. Pure script package, no arch-specific binaries.
endef

define Package/luci-app-online-hosts/conffiles
/etc/config/online_hosts
endef

define Build/Prepare
	mkdir -p $(PKG_BUILD_DIR)
endef

define Build/Compile
endef

define Package/luci-app-online-hosts/install
	$(INSTALL_DIR) $(1)/etc/config $(1)/etc/init.d
	$(INSTALL_DIR) $(1)/usr/libexec/rpcd
	$(INSTALL_DIR) $(1)/usr/share/rpcd/acl.d
	$(INSTALL_DIR) $(1)/usr/share/luci-online-hosts
	$(INSTALL_DIR) $(1)/www/luci-static/resources/online-hosts/oui
	$(CP) ./files/. $(1)/
	chmod 755 $(1)/etc/init.d/luci-online-hosts
	chmod 755 $(1)/usr/libexec/rpcd/luci.online-hosts
endef

define Package/luci-app-online-hosts/postinst
#!/bin/sh
[ -n "$${IPKG_INSTROOT}" ] || {
	/etc/init.d/luci-online-hosts enable
	/etc/init.d/luci-online-hosts restart
	/etc/init.d/rpcd restart
	rm -f /tmp/luci-indexcache /tmp/luci-indexcache.*.json
}
exit 0
endef

define Package/luci-app-online-hosts/prerm
#!/bin/sh
[ -n "$${IPKG_INSTROOT}" ] || /etc/init.d/luci-online-hosts stop
exit 0
endef

$(eval $(call BuildPackage,luci-app-online-hosts))
