include $(TOPDIR)/rules.mk

PKG_NAME:=luci-app-maofan-home-revisions
PKG_VERSION:=1.3.0
PKG_RELEASE:=1
PKG_LICENSE:=Apache-2.0
PKG_LICENSE_FILES:=
PKG_MAINTAINER:=local
PKGARCH:=all

include $(INCLUDE_DIR)/package.mk

define Package/luci-app-maofan-home-revisions
  SECTION:=luci
  CATEGORY:=LuCI
  SUBMENU:=3. Applications
  TITLE:=MaoFan 1.2.0 dashboard device icons and system log shortcut
  DEPENDS:=+luci-base +rpcd +luci-app-maofan +luci-theme-maofan
endef

define Package/luci-app-maofan-home-revisions/description
Homepage client list and device details show vendor icons with an offline OUI DB.
System log shortcut stays reachable via the Maofan dashboard fallback.
endef

define Build/Compile
endef

define Package/luci-app-maofan-home-revisions/install
	$(CP) ./files/. $(1)/
endef

define Package/luci-app-maofan-home-revisions/preinst
#!/bin/sh
set -eu
root=$${IPKG_INSTROOT:-}
test -f "$$root/usr/share/ucode/luci/template/header.ut" || { echo "MaoFan requires ucode LuCI" >&2; exit 1; }
hash=$$(sha256sum "$$root/www/luci-static/resources/maofan/dashboard.js" 2>/dev/null | cut -d " " -f 1)
case "$$hash" in
7e440b85d731105e1974814c7e3d3b18dc10a6bc791f20898ef0219ed385ebd5|69ad03379647f8713876738cea0608496a6503c983398d16be27b51060b37408) ;;
*) echo "Install MaoFan v1.3.0 (721ab75) first. Unsupported asset: /www/luci-static/resources/maofan/dashboard.js" >&2; exit 1 ;;
esac
hash=$$(sha256sum "$$root/www/luci-static/resources/maofan/overlays.js" 2>/dev/null | cut -d " " -f 1)
case "$$hash" in
37c1e758454bb7cd0370be242d1d6e6ee905c90a486f7f3025cbc9e207d1b677|688978f57fd0793f039225ac295cbdad7ec366c142463b7b4545a0c7449a6bff) ;;
*) echo "Install MaoFan v1.3.0 (721ab75) first. Unsupported asset: /www/luci-static/resources/maofan/overlays.js" >&2; exit 1 ;;
esac
hash=$$(sha256sum "$$root/usr/share/maofan/snapshot.uc" 2>/dev/null | cut -d " " -f 1)
case "$$hash" in
69858f10b54a697274d08f162b314d38f1c22a22050a2987a9a6adfd42ebf03d|2dc5a3d16fca82e0ac009290ade3b69386301c45d697f5a8444a7829308061e2) ;;
*) echo "Install MaoFan v1.3.0 (721ab75) first. Unsupported asset: /usr/share/maofan/snapshot.uc" >&2; exit 1 ;;
esac
endef

define Package/luci-app-maofan-home-revisions/postinst
#!/bin/sh
set -e
"$${IPKG_INSTROOT:-}/usr/libexec/maofan-home-revisions" apply
[ -z "$${IPKG_INSTROOT:-}" ] || exit 0
rm -f /tmp/luci-indexcache*.json
/etc/init.d/rpcd reload
endef

define Package/luci-app-maofan-home-revisions/prerm
#!/bin/sh
set -e
[ "$${1:-}" != upgrade ] || exit 0
"$${IPKG_INSTROOT:-}/usr/libexec/maofan-home-revisions" restore
endef

define Package/luci-app-maofan-home-revisions/postrm
#!/bin/sh
[ -z "$${IPKG_INSTROOT:-}" ] || exit 0
rm -f /tmp/luci-indexcache*.json
/etc/init.d/rpcd reload
endef

$(eval $(call BuildPackage,luci-app-maofan-home-revisions))
