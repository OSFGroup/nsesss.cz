import Foundation
import PDFKit
let url=URL(fileURLWithPath:CommandLine.arguments[1])
guard let d=PDFDocument(url:url) else { fatalError("Cannot open PDF") }
let pages=(0..<d.pageCount).map { i in ["page": i+1, "text": d.page(at:i)?.string ?? ""] as [String:Any] }
let data=try JSONSerialization.data(withJSONObject:["pages":pages],options:[.sortedKeys])
FileHandle.standardOutput.write(data)
