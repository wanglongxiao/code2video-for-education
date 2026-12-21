import AVFoundation
import Foundation

// A file-only bridge. It never opens a UI or plays audio through the speakers.
struct Request: Decodable {
    let text: String
    let voice: String
    let output: String
    let rate: Float
}

func emit(_ value: Any) throws {
    let data = try JSONSerialization.data(withJSONObject: value, options: [.sortedKeys])
    print(String(decoding: data, as: UTF8.self))
}

if CommandLine.arguments.count == 2 && CommandLine.arguments[1] == "voices" {
    try emit(AVSpeechSynthesisVoice.speechVoices().map {
        ["id": $0.identifier, "language": $0.language, "name": $0.name,
         "quality": String($0.quality.rawValue)]
    })
} else {
    guard CommandLine.arguments.count == 2 else {
        fatalError("Expected voices or a synthesis request JSON path.")
    }
    let request = try JSONDecoder().decode(
        Request.self, from: Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))
    guard let voice = AVSpeechSynthesisVoice(identifier: request.voice) else {
        fatalError("The requested installed voice is unavailable.")
    }
    let utterance = AVSpeechUtterance(string: request.text)
    utterance.voice = voice
    utterance.rate = request.rate
    let synth = AVSpeechSynthesizer()
    var file: AVAudioFile?
    var completed = false
    var samples: AVAudioFramePosition = 0
    var failure: Error?
    synth.write(utterance) { buffer in
        guard let pcm = buffer as? AVAudioPCMBuffer else { return }
        if pcm.frameLength == 0 {
            completed = true
            return
        }
        do {
            if file == nil {
                file = try AVAudioFile(forWriting: URL(fileURLWithPath: request.output),
                                       settings: pcm.format.settings)
            }
            try file?.write(from: pcm)
            samples += AVAudioFramePosition(pcm.frameLength)
        } catch {
            failure = error
            completed = true
        }
    }
    let deadline = Date().addingTimeInterval(120)
    while !completed && Date() < deadline {
        RunLoop.current.run(until: Date().addingTimeInterval(0.01))
    }
    file = nil
    if let failure = failure { throw failure }
    guard completed && samples > 0 else { fatalError("Speech output was empty or timed out.") }
    try emit(["status": "passed", "samples": samples, "voice": voice.identifier,
              "language": voice.language])
}
