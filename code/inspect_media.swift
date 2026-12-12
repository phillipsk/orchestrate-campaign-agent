// Native image evidence. Coordinates refer to the supplied, uncropped frame.
import CoreGraphics
import Foundation
import ImageIO
import Vision

struct Observation: Codable {
    let text: [String]
    let textBottom: [Double]
    let labels: [String]
    let faces: Int
    let colors: [String: Double]
}

// Exclude the white studio background and the border when estimating product color.
func colorFractions(_ image: CGImage) -> [String: Double] {
    let size = 96
    var pixels = [UInt8](repeating: 0, count: size * size * 4)
    guard let context = CGContext(data: &pixels, width: size, height: size,
                                  bitsPerComponent: 8, bytesPerRow: size * 4,
                                  space: CGColorSpaceCreateDeviceRGB(),
                                  bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else {
        return [:]
    }
    context.draw(image, in: CGRect(x: 0, y: 0, width: size, height: size))
    var counts: [String: Double] = [:]
    var included = 0.0
    for y in 16..<80 {
        for x in 16..<80 {
            let index = (y * size + x) * 4
            let r = Int(pixels[index]), g = Int(pixels[index + 1]), b = Int(pixels[index + 2])
            let high = max(r, g, b), low = min(r, g, b)
            if low > 246 { continue }
            included += 1
            let luminance = (3 * r + 6 * g + b) / 10
            if luminance < 90 { counts["dark", default: 0] += 1 }
            if luminance > 175 { counts["light", default: 0] += 1 }
            if high - low < 24 { continue }
            if g > r + 4 && g > b + 6 { counts["green", default: 0] += 1 }
            if b > r + 15 && b > g + 6 { counts["blue", default: 0] += 1 }
            if r > g + 10 && b > g + 10 { counts["purple", default: 0] += 1 }
            if r > g + 24 && r > b + 18 && g < 88 { counts["dark red", default: 0] += 1 }
        }
    }
    return counts.mapValues { round(1000 * $0 / max(1, included)) / 1000 }
}

func inspect(_ filename: String) throws -> Observation {
    let url = URL(fileURLWithPath: filename)
    guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
        throw CocoaError(.fileReadCorruptFile)
    }
    let text = VNRecognizeTextRequest()
    text.recognitionLevel = .accurate
    text.minimumTextHeight = 0.004
    let classification = VNClassifyImageRequest()
    let detection = VNDetectFaceRectanglesRequest()
    let handler = VNImageRequestHandler(cgImage: image, options: [:])
    try handler.perform([text, classification, detection])
    let lines = (text.results ?? []).compactMap { item -> (String, Double)? in
        guard let line = item.topCandidates(1).first else { return nil }
        return (line.string, round((1 - item.boundingBox.minY) * 1000) / 1000)
    }
    return Observation(
        text: lines.map { $0.0 },
        textBottom: lines.map { $0.1 },
        labels: (classification.results ?? []).filter { $0.confidence >= 0.16 }.prefix(10).map { $0.identifier },
        faces: (detection.results ?? []).count,
        colors: colorFractions(image)
    )
}

var observations: [String: Observation] = [:]
for filename in CommandLine.arguments.dropFirst() {
    observations[filename] = try autoreleasepool { try inspect(filename) }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(observations))
