#!/usr/bin/env swift
import Foundation
import Vision

let usage = """
Usage: ocr_image.swift IMAGE [--json | --output FILE]
Recognize Simplified Chinese and English with macOS Vision.
By default, print recognized lines to stdout.
  --json         Print a JSON object with a lines array to stdout.
  --output FILE  Write that JSON object to a new file.
"""

let arguments = Array(CommandLine.arguments.dropFirst())
if arguments == ["--help"] || arguments == ["-h"] {
    print(usage)
    exit(0)
}

guard let imagePath = arguments.first, !imagePath.hasPrefix("-") else {
    fail(usage)
}

let outputPath: String?
switch Array(arguments.dropFirst()) {
case [], ["--json"]:
    outputPath = nil
case let options where options.count == 2 && options[0] == "--output" && !options[1].isEmpty:
    outputPath = options[1]
default:
    fail(usage)
}

do {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["zh-Hans", "en-US"]
    request.usesLanguageCorrection = false
    let imageURL = URL(fileURLWithPath: imagePath)
    try VNImageRequestHandler(url: imageURL).perform([request])
    let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }

    if outputPath != nil || arguments.dropFirst().first == "--json" {
        var data = try JSONEncoder().encode(["lines": lines])
        data.append(0x0a)
        if let outputPath {
            try data.write(to: URL(fileURLWithPath: outputPath), options: .withoutOverwriting)
        } else {
            try FileHandle.standardOutput.write(contentsOf: data)
        }
    } else {
        for line in lines {
            print(line)
        }
    }
} catch {
    fail("OCR failed: \(error.localizedDescription)")
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(2)
}
