import Foundation
import Vision
import AppKit
let dir=CommandLine.arguments[1]
var result:[String:[String]]=[:]
for file in try FileManager.default.contentsOfDirectory(atPath:dir).sorted() where file.hasSuffix(".png") && !file.contains("cover") {
 let url=URL(fileURLWithPath:dir).appendingPathComponent(file)
 let req=VNRecognizeTextRequest();req.recognitionLevel = .accurate;req.recognitionLanguages=["en-US"];req.usesLanguageCorrection=false
 do {try VNImageRequestHandler(url:url).perform([req]);result[file]=(req.results ?? []).compactMap{$0.topCandidates(1).first?.string}} catch {result[file]=[]}
}
let data=try JSONSerialization.data(withJSONObject:result,options:[.prettyPrinted,.sortedKeys])
FileHandle.standardOutput.write(data)
