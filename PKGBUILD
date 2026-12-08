# Maintainer: WoWo-kun <imamyabunaiya13@gmail.com>
pkgname=ajazz-aj199-max-carbon-fiber-driver
pkgver=0.1.5
pkgrel=1
pkgdesc="GTK4 configurator for the AJAZZ AJ199 Max Carbon Fiber mouse"
arch=('any')
url="https://github.com/xcvbn13/aj199-max-carbon-fiber-linux"
license=('MIT')
depends=('python' 'python-gobject' 'gtk4')
conflicts=('aj199-max-carbon-fiber-linux')
replaces=('aj199-max-carbon-fiber-linux')
_repo=aj199-max-carbon-fiber-linux
source=("$pkgname-$pkgver.tar.gz::$url/archive/refs/tags/v$pkgver.tar.gz")
sha256sums=('b1436830a63e56baa612cdb7655fb076d093ef0a50b240b3c1d9736378350067')

package() {
    cd "$_repo-$pkgver"
    install -Dm755 packaging/bin/ajazz-max "$pkgdir/usr/bin/ajazz-max"
    install -Dm755 packaging/bin/ajazz-max-cli "$pkgdir/usr/bin/ajazz-max-cli"
    install -Dm644 ajazz.py "$pkgdir/usr/lib/ajazz-max/ajazz.py"
    install -Dm644 ajazz_gui.py "$pkgdir/usr/lib/ajazz-max/ajazz_gui.py"
    install -Dm644 mouse.png "$pkgdir/usr/lib/ajazz-max/mouse.png"
    install -Dm644 99-ajazz.rules "$pkgdir/usr/lib/udev/rules.d/99-ajazz.rules"
    install -Dm644 packaging/ajazz-max.desktop \
        "$pkgdir/usr/share/applications/ajazz-max.desktop"
    install -Dm644 packaging/org.ajazz.ajazzmax.metainfo.xml \
        "$pkgdir/usr/share/metainfo/org.ajazz.ajazzmax.metainfo.xml"
    for size in 64 128 256; do
        install -Dm644 "packaging/icons/ajazz-max-$size.png" \
            "$pkgdir/usr/share/icons/hicolor/${size}x${size}/apps/ajazz-max.png"
    done
    install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
