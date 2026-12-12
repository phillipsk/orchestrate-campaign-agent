import Foundation
import Vision

struct Observation: Codable {
    let text: [String]
    let labels: [String]
}

var observations: [String: Observation] = [:]
for filename in CommandLine.arguments.dropFirst() {
    let text = VNRecognizeTextRequest()
    text.recognitionLevel = .accurate
    let classification = VNClassifyImageRequest()
    let handler = VNImageRequestHandler(url: URL(fileURLWithPath: filename), options: [:])
    do {
        try handler.perform([text, classification])
        observations[filename] = Observation(
            text: (text.results ?? []).compactMap { $0.topCandidates(1).first?.string },
            labels: (classification.results ?? []).filter { $0.confidence >= 0.4 }.prefix(3).map { $0.identifier }
        )
    } catch {
        FileHandle.standardError.write(Data("Vision could not inspect \(filename): \(error)\n".utf8))
    }
}
FileHandle.standardOutput.write(try JSONEncoder().encode(observations))
