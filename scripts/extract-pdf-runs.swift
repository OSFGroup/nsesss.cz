import Foundation
import PDFKit
import AppKit

// Export the PDF text layer with font emphasis for the NSESSS content importer.
// Usage: swift -module-cache-path /tmp/nsesss-swift-cache scripts/extract-pdf-runs.swift SOURCE.pdf > runs.json
let path = CommandLine.arguments.dropFirst().first ?? ""
guard let document = PDFDocument(url: URL(fileURLWithPath: path)) else {
    fputs("Cannot open PDF: \(path)\n", stderr)
    exit(2)
}
var pages: [[String: Any]] = []
for pageIndex in 0..<document.pageCount {
    guard let attributed = document.page(at: pageIndex)?.attributedString else { continue }
    var runs: [[String: Any]] = []
    attributed.enumerateAttributes(in: NSRange(location: 0, length: attributed.length), options: []) { attrs, range, _ in
        let text = (attributed.string as NSString).substring(with: range)
        guard !text.isEmpty else { return }
        let font = attrs[.font] as? NSFont
        let traits = font.map { NSFontManager.shared.traits(of: $0) } ?? []
        runs.append(["text": text, "bold": traits.contains(.boldFontMask), "italic": traits.contains(.italicFontMask)])
    }
    pages.append(["page": pageIndex + 1, "runs": runs])
}
let output = try JSONSerialization.data(withJSONObject: ["pages": pages], options: [.sortedKeys])
FileHandle.standardOutput.write(output)
