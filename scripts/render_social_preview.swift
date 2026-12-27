import AppKit
import Foundation
let width = 1280, height = 640
let bitmap = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: width, pixelsHigh: height,
    bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
    colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
let context = NSGraphicsContext(bitmapImageRep: bitmap)!
NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = context
func color(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat) -> NSColor {
    NSColor(calibratedRed: r/255, green: g/255, blue: b/255, alpha: 1)
}
let navy = color(16,28,52), gold = color(244,198,94), white = color(242,246,255)
navy.setFill()
NSRect(x: 0, y: 0, width: width, height: height).fill()
gold.setFill()
NSRect(x: 72, y: 90, width: 1136, height: 3).fill()
func text(_ value: String, _ point: NSPoint, _ size: CGFloat, _ weight: NSFont.Weight, _ color: NSColor) {
    (value as NSString).draw(at: point, withAttributes: [
        .font: NSFont.systemFont(ofSize: size, weight: weight), .foregroundColor: color])
}
if let icon = NSImage(contentsOfFile: "assets/icon.svg") {
    icon.draw(in: NSRect(x: 72, y: 365, width: 180, height: 180))
}
text("Research Vault Atlas", NSPoint(x: 72, y: 250), 72, .bold, white)
text("A local-first workspace for research and reusable knowledge", NSPoint(x: 76, y: 175), 29, .medium, gold)
text("LOCAL KNOWLEDGE  /  VERSIONED EVIDENCE", NSPoint(x: 76, y: 110), 17, .semibold, white)
NSGraphicsContext.restoreGraphicsState()
try bitmap.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "assets/social-preview.png"))
