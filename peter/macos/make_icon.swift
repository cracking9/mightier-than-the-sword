// Writes the app icons from the Midjourney render, with transparent rounded corners.
// Usage: peter/macos/make-icons.sh (compiles this and runs it on peter/icon-src/icon.png).
// Writes icon-1024.png, icon-512.png, icon-192.png and icon-180.png into <outdir>.
import AppKit
import CoreGraphics

let args = CommandLine.arguments
guard args.count == 3, let img = NSImage(contentsOfFile: args[1]),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { print("usage: make_icon <mj.png> <outdir>"); exit(1) }
let w = cg.width, h = cg.height

let space = CGColorSpaceCreateDeviceRGB()
// The render (Midjourney job cc4e1fe0, image 3, 21 Oct 2026) is full-bleed: the whole square render is the tile.
let side = min(w, h)
guard let tile = cg.cropping(to: CGRect(x: (w - side) / 2, y: (h - side) / 2, width: side, height: side)) else { print("crop failed"); exit(1) }

// macOS icon grid: an 824 px rounded tile centred in 1024.
func write(_ size: Int, _ name: String, full: Bool) {
    let c = CGContext(data: nil, width: size, height: size, bitsPerComponent: 8, bytesPerRow: 0, space: space,
                      bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    c.interpolationQuality = .high
    let s = CGFloat(size)
    let r = full ? CGRect(x: 0, y: 0, width: s, height: s) : CGRect(x: s * 100 / 1024, y: s * 100 / 1024, width: s * 824 / 1024, height: s * 824 / 1024)
    c.addPath(CGPath(roundedRect: r, cornerWidth: r.width * 0.225, cornerHeight: r.width * 0.225, transform: nil))
    c.clip()
    c.draw(tile, in: r)
    let rep = NSBitmapImageRep(cgImage: c.makeImage()!)
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: args[2] + "/" + name))
}
write(1024, "icon-1024.png", full: false)
write(512, "icon-512.png", full: true)  // web/maskable: full bleed
write(192, "icon-192.png", full: true)
write(180, "icon-180.png", full: true)
print("icons written to \(args[2])")
