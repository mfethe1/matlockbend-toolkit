// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "OpenClawNode",
    platforms: [.iOS(.v16), .macOS(.v13)],
    products: [
        .library(name: "OpenClawNode", targets: ["OpenClawNode"]),
    ],
    targets: [
        .target(
            name: "OpenClawNode",
            path: "Sources/OpenClawNode"
        ),
    ]
)
