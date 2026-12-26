// Works on shelf photos with macOS's own image tools. Called from catalogue/images.py.
//
//   shelfphoto open <photo> <full.jpg> <preview.jpg>   turn the photo upright and save it as JPEG
//   shelfphoto find <full.jpg>                         find the shelves
//   shelfphoto cut <full.jpg> <folder> <left> <top> <right> <bottom>
//                                                      cut out one shelf, whole and in three pieces
//
// Prints JSON. Positions are fractions of the photo's width and height, counted from the top left.
import CoreGraphics
import Foundation
import ImageIO
import UniformTypeIdentifiers

func fail(_ text: String) -> Never {
    FileHandle.standardError.write((text + "\n").data(using: .utf8)!)
    exit(1)
}

func load(_ path: String, longestSide: Int) -> CGImage {
    let options: [CFString: Any] = [
        kCGImageSourceCreateThumbnailFromImageAlways: true,
        kCGImageSourceCreateThumbnailWithTransform: true,
        kCGImageSourceThumbnailMaxPixelSize: longestSide,
    ]
    guard let source = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
        let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary)
    else { fail("This file cannot be opened as a photo.") }
    return image
}

func save(_ image: CGImage, _ path: String) {
    let url = URL(fileURLWithPath: path) as CFURL
    guard let out = CGImageDestinationCreateWithURL(url, UTType.jpeg.identifier as CFString, 1, nil)
    else { fail("Cannot write \(path).") }
    CGImageDestinationAddImage(
        out, image, [kCGImageDestinationLossyCompressionQuality: 0.92] as CFDictionary)
    if !CGImageDestinationFinalize(out) { fail("Cannot write \(path).") }
}

func shrink(_ image: CGImage, longestSide: Int) -> CGImage {
    let scale = Double(longestSide) / Double(max(image.width, image.height))
    if scale >= 1 { return image }
    let w = Int(Double(image.width) * scale), h = Int(Double(image.height) * scale)
    let context = CGContext(
        data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
        space: CGColorSpace(name: CGColorSpace.sRGB)!,
        bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
    context.interpolationQuality = .high
    context.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
    return context.makeImage()!
}

func printJSON(_ value: Any) {
    let data = try! JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
    print(String(data: data, encoding: .utf8)!)
}

/// Shelf boards are long, nearly straight lines that are wood-coloured and smooth all the way
/// across the middle of the photo. White and dark boards are not found.
func find(_ path: String) {
    let image = load(path, longestSide: 900), w = image.width, h = image.height
    var pixels = [UInt8](repeating: 0, count: w * h * 4)
    let context = CGContext(
        data: &pixels, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
        space: CGColorSpaceCreateDeviceRGB(),
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    context.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))

    var wood = [Bool](repeating: false, count: w * h)
    var light = [Double](repeating: 0, count: w * h)
    for i in 0..<w * h {
        let r = Double(pixels[i * 4]) / 255, g = Double(pixels[i * 4 + 1]) / 255
        let b = Double(pixels[i * 4 + 2]) / 255
        let high = max(r, g, b), range = high - min(r, g, b)
        light[i] = (r + g + b) / 3
        var hue = 0.0
        if range > 0 {
            hue = high == r ? 60 * (g - b) / range
                : high == g ? 60 * ((b - r) / range + 2) : 60 * ((r - g) / range + 4)
        }
        wood[i] = hue >= 12 && hue <= 46 && range / max(high, 0.01) >= 0.22 && high >= 0.32
    }
    let slopes = stride(from: -0.12, through: 0.12, by: 0.01)

    // How much of a line through (middle, y) looks like a board.
    func across(_ y: Double, _ slope: Double) -> Double {
        var good = 0.0, all = 0.0, previous = -1.0
        for x in stride(from: Int(Double(w) * 0.22), to: Int(Double(w) * 0.78), by: 3) {
            let row = Int((y + slope * Double(x - w / 2)).rounded())
            if row < 1 || row >= h - 1 { return 0 }
            let l = light[row * w + x]
            if wood[row * w + x] && (previous < 0 || abs(l - previous) < 0.09) { good += 1 }
            all += 1
            previous = l
        }
        return good / all
    }
    var boards: [(top: Double, bottom: Double, score: Double, slope: Double)] = []
    for y in 2..<(h - 2) {
        var score = 0.0, slope = 0.0
        for s in slopes {
            let value = across(Double(y), s)
            if value > score { (score, slope) = (value, s) }
        }
        if score < 0.80 { continue }
        if let last = boards.last, Double(y) - last.bottom <= 20 {
            boards[boards.count - 1].bottom = Double(y)
            if score > last.score {
                boards[boards.count - 1].score = score
                boards[boards.count - 1].slope = slope
            }
        } else {
            boards.append((Double(y), Double(y), score, slope))
        }
    }
    boards = boards.filter { $0.bottom - $0.top >= 3 }

    // The sides are near-vertical lines that stay smooth and wood-coloured past every shelf.
    // Pale sides are not accepted, because white books would pass for them.
    func down(_ x: Double, _ slope: Double) -> Double {
        var worst = 1.0
        for i in 0..<max(0, boards.count - 1) {
            let from = boards[i].bottom + 4, to = boards[i + 1].top - 4
            if to - from < 30 { continue }
            var good = 0.0, all = 0.0, previous = -1.0
            for y in stride(from: from, to: to, by: 3) {
                let column = Int((x + slope * (y - Double(h) / 2)).rounded())
                if column < 0 || column >= w { return 0 }
                let k = Int(y) * w + column, l = light[k]
                if wood[k] && (previous < 0 || abs(l - previous) < 0.07) { good += 1 }
                all += 1
                previous = l
            }
            worst = min(worst, good / max(all, 1))
        }
        return worst
    }
    func side(_ columns: [Int]) -> Double? {
        columns.first { x in slopes.contains { down(Double(x), $0) >= 0.9 } }.map(Double.init)
    }
    var left: Double?, right: Double?
    if boards.count > 2 {  // One shelf alone is too little evidence.
        left = side(Array(stride(from: Int(Double(w) * 0.30), to: 0, by: -1)))
        right = side(Array(Int(Double(w) * 0.70)..<w))
    }
    // The sides can be found too far in, so leave room. Too much is better than a cut-off book.
    let room = Double(w) * 0.025
    let x0 = max(0, (left ?? 0) - room), x1 = min(Double(w), (right ?? Double(w)) + room)
    var shelves: [[String: Double]] = []
    for (upper, lower) in zip(boards, boards.dropFirst()) {
        func ends(_ b: (top: Double, bottom: Double, score: Double, slope: Double)) -> [Double] {
            [x0, x1].map { (b.top + b.bottom) / 2 + b.slope * ($0 - Double(w) / 2) }
        }
        let top = max(0, ends(upper).min()! - 6), bottom = min(Double(h), ends(lower).max()! + 10)
        shelves.append(["top": top / Double(h), "bottom": bottom / Double(h)])
    }
    printJSON(["left": x0 / Double(w), "right": x1 / Double(w), "shelves": shelves])
}

func cut(_ path: String, _ folder: String, _ box: [Double]) {
    let image = load(path, longestSide: 20000)
    let w = Double(image.width), h = Double(image.height)
    func crop(_ x0: Double, _ x1: Double) -> CGImage {
        let area = CGRect(x: x0 * w, y: box[1] * h, width: (x1 - x0) * w, height: (box[3] - box[1]) * h)
        guard let part = image.cropping(to: area.integral) else { fail("The shelf is outside the photo.") }
        return part
    }
    save(shrink(crop(box[0], box[2]), longestSide: 5000), folder + "/shelf.jpg")
    // Neighbouring pieces overlap, so that a book on the border is whole in one of them.
    let third = (box[2] - box[0]) / 3, overlap = 0.024 * (box[2] - box[0])
    for (i, name) in ["a", "b", "c"].enumerated() {
        let x0 = max(box[0], box[0] + Double(i) * third - overlap)
        let x1 = min(box[2], box[0] + Double(i + 1) * third + overlap)
        save(shrink(crop(x0, x1), longestSide: 1540), folder + "/piece-\(name).jpg")
    }
    printJSON(["ok": true])
}

let a = CommandLine.arguments
switch a.count > 1 ? a[1] : "" {
case "open" where a.count == 5:
    let image = load(a[2], longestSide: 20000)
    save(image, a[3])
    save(shrink(image, longestSide: 1600), a[4])
    printJSON(["width": image.width, "height": image.height])
case "find" where a.count == 3:
    find(a[2])
case "cut" where a.count == 8:
    let box = a[4...7].compactMap(Double.init)
    if box.count != 4 || box[0] >= box[2] || box[1] >= box[3] { fail("Wrong shelf position.") }
    cut(a[2], a[3], box)
default:
    fail("usage: shelfphoto open|find|cut ...")
}
