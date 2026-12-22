include $(TOPDIR)/rules.mk

PKG_NAME:=luci-app-maofan-home-revisions
PKG_VERSION:=1.3.2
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
  TITLE:=MaoFan 1.3.2 dashboard OUI icons, log shortcut and storage fallback
  DEPENDS:=+luci-base +rpcd +luci-app-maofan +luci-theme-maofan
endef

define Package/luci-app-maofan-home-revisions/description
Homepage client list and device details show vendor icons with an offline OUI DB.
System log shortcut and storage fallback stay reachable for MaoFan 1.3.2.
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
b634231df3eb5845412cc7c092c42f65c3c6b76e6accdfe61b2a4b2a98c80759|bfd93b0ddeb11638236c3856ac3287627f6e3d5075433cf0ad2257f22f437c5b) ;;
*) echo "Install MaoFan v1.3.2 (b462e42b) first. Unsupported asset: /www/luci-static/resources/maofan/dashboard.js" >&2; exit 1 ;;
esac
hash=$$(sha256sum "$$root/www/luci-static/resources/maofan/overlays.js" 2>/dev/null | cut -d " " -f 1)
case "$$hash" in
54c0bbe1d6f1455b0bbb8499b1cbd5194bc245fc93ca89b30ced651060b6daee|33d5bdc45169f4e067894d844f5a493d38be698a9cc179c32991f1cdff249ae4) ;;
*) echo "Install MaoFan v1.3.2 (b462e42b) first. Unsupported asset: /www/luci-static/resources/maofan/overlays.js" >&2; exit 1 ;;
esac
hash=$$(sha256sum "$$root/usr/share/maofan/snapshot.uc" 2>/dev/null | cut -d " " -f 1)
case "$$hash" in
b094197ff6cf0beaadaa40cd4abb580d91fe4477f4cf05744963c3cb9c0d517c|1779ed3691d375586dd3e4e05ac14aabf3af800b851fff26fc05b3f9e260a254) ;;
*) echo "Install MaoFan v1.3.2 (b462e42b) first. Unsupported asset: /usr/share/maofan/snapshot.uc" >&2; exit 1 ;;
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
