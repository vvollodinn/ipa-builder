// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "Pulse",
    platforms: [.iOS(.v17)],
    products: [.library(name: "Pulse", targets: ["Pulse"])],
    targets: [.target(name: "Pulse")]
)
