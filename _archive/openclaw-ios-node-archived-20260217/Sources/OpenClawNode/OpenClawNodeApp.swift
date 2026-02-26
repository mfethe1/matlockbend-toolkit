// Placeholder — the actual @main App entry point lives in the Xcode project.
// This file ensures the Swift package compiles.

#if os(iOS)
import Foundation

/// Entry point helper for the OpenClaw iOS Node app.
/// The actual SwiftUI App struct is in the Xcode project target.
public enum OpenClawNode {
    public static let version = "1.0.0"
    public static let bundleId = "ai.openclaw.node"
}
#endif
