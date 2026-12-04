// Penampil 3D bangunan (gui/penampil3d.py). Data elemen dari model Python `adegan`, kamera & seleksi dari `backend`.
//   Seret kiri  : putar          Seret kanan / tengah : geser
//   Roda mouse  : zoom           Klik : pilih elemen       Dobel klik : fokus ke elemen
import QtQuick
import QtQuick3D

Item {
    id: root

    // latar bergradasi (langit terang di atas, gelap di bawah): bangunan tampak lebih berdimensi daripada latar polos
    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0.0; color: backend.warnaLatarAtas }
            GradientStop { position: 1.0; color: backend.warnaLatarBawah }
        }
    }

    View3D {
        id: view
        anchors.fill: parent
        camera: kamera
        renderMode: View3D.Offscreen
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            clearColor: "transparent"
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            // oklusi ambien: sudut pertemuan dinding-lantai-kolom sedikit lebih gelap (kesan kedalaman)
            aoEnabled: backend.oklusi
            aoStrength: 55
            aoDistance: 0.45
            aoSoftness: 45
            aoSampleRate: 3
        }

        Node {
            id: poros
            position: backend.pusat
            eulerRotation: backend.rotasi
            Behavior on position { enabled: backend.animasi; Vector3dAnimation { duration: 450; easing.type: Easing.InOutCubic } }
            Behavior on eulerRotation { enabled: backend.animasi; Vector3dAnimation { duration: 450; easing.type: Easing.InOutCubic } }

            PerspectiveCamera {
                id: kamera
                z: backend.jarak
                clipNear: 0.1
                clipFar: 5000
                fieldOfView: backend.fov
                Behavior on z { enabled: backend.animasi; NumberAnimation { duration: 450; easing.type: Easing.InOutCubic } }
            }
            // lampu ikut kamera: sisi yang menghadap pengguna selalu terang
            DirectionalLight { eulerRotation: Qt.vector3d(-35, -30, 0); brightness: 0.80; ambientColor: Qt.rgba(0.40, 0.40, 0.43, 1) }
        }
        // matahari tetap dari kiri atas: bidang atas (atap, pelat) lebih terang dari bidang tegak
        DirectionalLight { eulerRotation: Qt.vector3d(-62, 38, 0); brightness: 0.55; color: Qt.rgba(1.0, 0.97, 0.92, 1) }

        // grid lantai di muka tanah (±0,00), memudar ke tepi
        Model {
            visible: backend.grid
            geometry: gridLantai
            pickable: false
            castsShadows: false
            receivesShadows: false
            materials: PrincipledMaterial {
                lighting: PrincipledMaterial.NoLighting
                vertexColorsEnabled: true
                baseColor: backend.warnaGrid
                alphaMode: PrincipledMaterial.Blend
            }
        }

        Repeater3D {
            model: adegan
            delegate: Model {
                id: elemen
                property string gid: model.gid
                geometry: model.geom
                visible: model.tampil
                pickable: model.klik
                materials: PrincipledMaterial {
                    baseColor: model.warna
                    roughness: 0.78
                    metalness: 0.0
                    emissiveFactor: Qt.vector3d(model.warna.r * model.sinar, model.warna.g * model.sinar, model.warna.b * model.sinar)
                    opacity: model.buram
                    alphaMode: model.buram < 0.999 ? PrincipledMaterial.Blend : PrincipledMaterial.Opaque
                    cullMode: Material.NoCulling
                }
                // garis tepi elemen (sudut kolom, tepi pelat, kusen): bentuk terbaca jelas seperti gambar kerja
                Model {
                    visible: backend.tepi && !!model.garis
                    geometry: model.garis
                    pickable: false
                    castsShadows: false
                    receivesShadows: false
                    materials: PrincipledMaterial {
                        lighting: PrincipledMaterial.NoLighting
                        baseColor: model.sinar > 0.135 ? backend.warnaTepiPilih : backend.warnaTepi
                        opacity: Math.min(1.0, model.buram * 1.6)
                        alphaMode: PrincipledMaterial.Blend
                    }
                }
            }
        }

        // besi beton (IfcReinforcingBar) per elemen induk; tampil di mode "Besi beton"
        Repeater3D {
            model: adeganBesi
            delegate: Model {
                property string gid: model.gid
                geometry: model.geom
                visible: model.tampil
                pickable: model.klik
                materials: PrincipledMaterial {
                    baseColor: model.warna
                    roughness: 0.45
                    metalness: 0.35
                    emissiveFactor: Qt.vector3d(model.warna.r * model.sinar, model.warna.g * model.sinar, model.warna.b * model.sinar)
                    cullMode: Material.NoCulling
                }
            }
        }

        TapHandler {
            acceptedButtons: Qt.LeftButton
            onTapped: (titik) => {
                var r = view.pick(titik.position.x, titik.position.y)
                backend.pilih(r.objectHit ? r.objectHit.gid : "")
            }
            onDoubleTapped: (titik) => {
                var r = view.pick(titik.position.x, titik.position.y)
                if (r.objectHit) backend.fokus(r.objectHit.gid)
            }
        }
        HoverHandler {
            id: sorot
            onPointChanged: {
                var r = view.pick(sorot.point.position.x, sorot.point.position.y)
                backend.sorot(r.objectHit ? r.objectHit.gid : "")
            }
            onHoveredChanged: if (!hovered) backend.sorot("")
        }
        DragHandler {
            id: putar
            target: null
            acceptedButtons: Qt.LeftButton
            property point awal
            property vector3d rot
            onActiveChanged: if (active) { awal = centroid.position; rot = backend.rotasi }
            onCentroidChanged: if (active) {
                var dx = centroid.position.x - awal.x
                var dy = centroid.position.y - awal.y
                backend.rotasi = Qt.vector3d(Math.max(-89, Math.min(89, rot.x - dy * 0.35)), rot.y - dx * 0.35, 0)
            }
        }
        DragHandler {
            id: geser
            target: null
            acceptedButtons: Qt.RightButton | Qt.MiddleButton
            property point awal
            property vector3d pos
            onActiveChanged: if (active) { awal = centroid.position; pos = backend.pusat }
            onCentroidChanged: if (active) {
                // 1 piksel layar = lebar dunia yang terlihat di jarak poros / tinggi tampilan
                var k = 2 * backend.jarak * Math.tan(backend.fov * Math.PI / 360) / Math.max(view.height, 1)
                var dx = centroid.position.x - awal.x
                var dy = centroid.position.y - awal.y
                backend.pusat = pos.minus(poros.right.times(dx * k)).plus(poros.up.times(dy * k))
            }
        }
        WheelHandler {
            acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
            onWheel: (ev) => { backend.zoom(ev.angleDelta.y) }
        }
    }

    // garis ukur (dimensi3d.py): digambar 2D di atas tampilan 3D memakai proyeksi kamera yang sama, sehingga garis
    // dan angka meter tetap tajam, terbaca, dan tidak tertutup elemen. Data per sisi pandang; dipilih sisi yang
    // menghadap kamera. Tidak menerima klik (klik tetap ke elemen di baliknya).
    Canvas {
        id: dimensi
        anchors.fill: parent
        visible: backend.dimensi
        property var ukuran: backend.gambarDimensi
        onUkuranChanged: requestPaint()
        onVisibleChanged: if (visible) requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections {
            target: poros
            function onPositionChanged() { dimensi.requestPaint() }
            function onEulerRotationChanged() { dimensi.requestPaint() }
        }
        Connections {
            target: kamera
            function onZChanged() { dimensi.requestPaint() }
        }

        // kamera orbit = posisi poros + Ry(yaw) * Rx(pitch) * (0, 0, jarak), memandang ke -Z lokal
        function kameraKini() {
            var rx = poros.eulerRotation.x * Math.PI / 180, ry = poros.eulerRotation.y * Math.PI / 180
            var cx = Math.cos(rx), sx = Math.sin(rx), cy = Math.cos(ry), sy = Math.sin(ry)
            var b = [sy * cx, -sx, cy * cx]
            var d = kamera.z
            return { p: [poros.position.x + b[0] * d, poros.position.y + b[1] * d, poros.position.z + b[2] * d],
                     r: [cy, 0, -sy], u: [sy * sx, cx, cy * sx], b: b, sy: sy, cy: cy,
                     f: 1 / Math.tan(backend.fov * Math.PI / 360) }
        }
        function layar(k, x, y, z) {
            var dx = x - k.p[0], dy = y - k.p[1], dz = z - k.p[2]
            var dalam = -(dx * k.b[0] + dy * k.b[1] + dz * k.b[2])
            if (dalam < 0.05) return null  // di belakang kamera
            var qx = dx * k.r[0] + dy * k.r[1] + dz * k.r[2]
            var qy = dx * k.u[0] + dy * k.u[1] + dz * k.u[2]
            var asp = width / Math.max(height, 1)
            return [(qx / dalam * k.f / asp + 1) / 2 * width, (1 - qy / dalam * k.f) / 2 * height]
        }
        function sisi(k) { return (k.sy < 0 ? "-1" : "1") + "," + (k.cy < 0 ? "-1" : "1") }
        // rantai tinggi di sudut denah yang paling kiri di layar: berada di tepi bangunan, tidak menutupinya
        function pojokKiri(k, daftar) {
            if (!daftar) return null
            var hasil = null, xmin = 1e9
            for (var kunci in daftar) {
                var d = daftar[kunci].dasar
                var p = layar(k, d[0], d[1], d[2])
                if (p && p[0] < xmin) { xmin = p[0]; hasil = daftar[kunci] }
            }
            return hasil
        }

        function gambarGaris(ctx, k, daftar, warna) {
            for (var i = 0; i < daftar.length; i++) {
                var g = daftar[i]
                if (searahPandang(k, g)) continue
                var a = layar(k, g[0], g[1], g[2]), b = layar(k, g[3], g[4], g[5])
                if (!a || !b) continue
                ctx.strokeStyle = warna
                ctx.globalAlpha = g[6] === 1 ? 0.55 : 1.0
                ctx.lineWidth = g[6] === 1 ? 1 : 1.4
                ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke()
                if (g[6] === 0) {  // tanda miring di kedua ujung garis ukur (gaya gambar kerja)
                    var dx = b[0] - a[0], dy = b[1] - a[1], n = Math.sqrt(dx * dx + dy * dy)
                    if (n < 2) continue
                    var ux = dx / n, uy = dy / n, t = 5
                    var mx = (ux - uy) * t * 0.7071, my = (uy + ux) * t * 0.7071
                    ctx.lineWidth = 1.8
                    ctx.beginPath()
                    ctx.moveTo(a[0] - mx, a[1] - my); ctx.lineTo(a[0] + mx, a[1] + my)
                    ctx.moveTo(b[0] - mx, b[1] - my); ctx.lineTo(b[0] + mx, b[1] + my)
                    ctx.stroke()
                }
            }
            ctx.globalAlpha = 1.0
        }
        // label angka: kotak berlatar di tengah garis ukur. Dilewati bila garisnya hampir searah pandangan, bila
        // segmennya lebih pendek dari teksnya di layar (muncul saat diperbesar), atau bila menabrak label yang sudah
        // digambar (urutan daftar = prioritas)
        function gambarLabel(ctx, k, daftar, garis, pilih, terpakai) {
            for (var i = 0; i < daftar.length; i++) {
                var l = daftar[i]
                var p = layar(k, l[0], l[1], l[2])
                if (!p) continue
                var ringkas = l[4] === 2, elev = l[4] === 1
                if (elev && Math.abs(k.b[1]) > 0.94) continue  // pandangan atas: rantai tinggi tidak terlihat
                ctx.font = (ringkas ? "bold " : "") + (elev ? "10px" : ringkas ? "12px" : "11px") + " sans-serif"
                var w = ctx.measureText(l[3]).width + (elev ? 8 : 12), h = elev ? 16 : ringkas ? 22 : 18
                if (l[4] === 0) {
                    var panjang = panjangGaris(k, garis, l)
                    if (panjang === -2 || (panjang >= 0 && panjang < w + 6)) continue
                }
                var x = p[0] - w / 2, y = p[1] - h / 2
                var tabrak = false
                for (var j = 0; j < terpakai.length && !tabrak; j++) {
                    var r = terpakai[j]
                    tabrak = x < r[0] + r[2] + 2 && r[0] < x + w + 2 && y < r[1] + r[3] + 2 && r[1] < y + h + 2
                }
                if (tabrak && !ringkas) continue
                terpakai.push([x, y, w, h])
                ctx.fillStyle = pilih && ringkas ? backend.warnaPilih : backend.warnaLabel  // kuning logo, teks gelap
                ctx.globalAlpha = elev ? 0.85 : 0.94
                ctx.beginPath()
                ctx.roundedRect(x, y, w, h, 5, 5)
                ctx.fill()
                ctx.globalAlpha = 1.0
                ctx.strokeStyle = pilih ? backend.warnaDimensiPilih : backend.warnaGaris
                ctx.lineWidth = 1
                ctx.stroke()
                ctx.fillStyle = pilih && ringkas ? "#141414" : (pilih ? backend.warnaDimensiPilih : backend.warnaTeks)
                ctx.textAlign = "center"
                ctx.textBaseline = "middle"
                ctx.fillText(l[3], x + w / 2, y + h / 2 + 0.5)
            }
        }
        // panjang di layar garis ukur yang titik tengahnya = posisi label: -1 bila tidak ditemukan / di belakang
        // kamera, -2 bila garisnya hampir searah pandangan (tersembunyi)
        function panjangGaris(k, garis, l) {
            for (var i = 0; i < garis.length; i++) {
                var g = garis[i]
                if (g[6] !== 0) continue
                if (Math.abs((g[0] + g[3]) / 2 - l[0]) > 1e-4 || Math.abs((g[1] + g[4]) / 2 - l[1]) > 1e-4
                        || Math.abs((g[2] + g[5]) / 2 - l[2]) > 1e-4) continue
                if (searahPandang(k, g)) return -2
                var a = layar(k, g[0], g[1], g[2]), b = layar(k, g[3], g[4], g[5])
                if (!a || !b) return -1
                return Math.sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]))
            }
            return -1
        }
        // garis yang hampir searah arah pandang (< ±20°) terlihat sebagai titik / garis memanjang ke kamera: disembunyikan.
        // Garis bantu membawa arah garis ukurnya (g[7..9]) dan ikut disembunyikan bersama garis ukur itu
        function searahPandang(k, g) {
            if (g.length > 9 && Math.abs(g[7] * k.b[0] + g[8] * k.b[1] + g[9] * k.b[2]) > 0.94) return true
            var dx = g[3] - g[0], dy = g[4] - g[1], dz = g[5] - g[2]
            var n = Math.sqrt(dx * dx + dy * dy + dz * dz)
            return n > 1e-6 && Math.abs((dx * k.b[0] + dy * k.b[1] + dz * k.b[2]) / n) > 0.94
        }

        onPaint: {
            var ctx = getContext("2d")
            ctx.reset()
            if (!ukuran) return
            var k = kameraKini(), s = sisi(k)
            var b = ukuran.bangunan || {}
            var bg = b.sisi ? b.sisi[s] : null
            var tg = pojokKiri(k, b.tinggi)
            var el = ukuran.elemen ? ukuran.elemen[s] : null
            var terpakai = []  // kotak label yang sudah digambar; label elemen terpilih didahulukan
            if (bg) gambarGaris(ctx, k, bg.garis, backend.warnaDimensi)
            if (tg) gambarGaris(ctx, k, tg.garis, backend.warnaDimensi)
            if (el) gambarGaris(ctx, k, el.garis, backend.warnaDimensiPilih)
            if (el) gambarLabel(ctx, k, el.label, el.garis, true, terpakai)
            if (bg) gambarLabel(ctx, k, bg.label, bg.garis, false, terpakai)
            if (tg) gambarLabel(ctx, k, tg.label, tg.garis, false, terpakai)
        }
    }

    Rectangle {
        id: labelSorot
        visible: backend.teksSorot !== "" && sorot.hovered
        x: Math.min(sorot.point.position.x + 16, root.width - width - 8)
        y: Math.max(sorot.point.position.y - height - 10, 8)
        radius: 8
        color: backend.warnaLabel
        border.color: backend.warnaGaris
        width: teksSorot.implicitWidth + 20
        height: teksSorot.implicitHeight + 12
        Text {
            id: teksSorot
            anchors.centerIn: parent
            text: backend.teksSorot
            color: backend.warnaTeks
            font.pixelSize: 12
            textFormat: Text.RichText
        }
    }
}
