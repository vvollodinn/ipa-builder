import SwiftUI

@main
struct Pulse: App {
    var body: some Scene {
        WindowGroup { Counter() }
    }
}

struct Counter: View {
    @State private var count = 0

    var body: some View {
        VStack(spacing: 24) {
            Text("PULSE").font(.headline).tracking(4).foregroundStyle(.secondary)
            Text(String(count))
                .font(.system(size: 88, weight: .bold, design: .rounded))
                .monospacedDigit()
                .contentTransition(.numericText())
            Button("Add a beat") {
                withAnimation { count += 1 }
            }
            .buttonStyle(.borderedProminent)
            .controlSize(.large)
            Button("Reset") { count = 0 }.disabled(count == 0)
        }
    }
}
