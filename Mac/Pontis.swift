import SwiftUI
import AppKit
import Virtualization

@MainActor final class Builder: ObservableObject {
    @Published var phase = "Apple Silicon  ·  ARM64"
    @Published var busy = false
    @Published var progress: Double?
    @Published var started = Date()
    @Published var failure: String?
    @Published var iso: URL?
    private var job: Task<Void, Never>?
    private var vm: VZVirtualMachine?
    var folder: URL?

    func start() {
        guard !busy else { return }
        busy = true
        failure = nil
        progress = nil
        started = Date()
        iso = nil
        folder = nil
        phase = "Préparation de Linux…"
        job = Task {
            let files = FileManager.default
            let work = files.temporaryDirectory.appendingPathComponent(UUID().uuidString)
            let activity = ProcessInfo.processInfo.beginActivity(options: [.idleSystemSleepDisabled, .userInitiated], reason: "Pontis OS")
            defer {
                ProcessInfo.processInfo.endActivity(activity)
                vm = nil
                try? files.removeItem(at: work)
                busy = false
                job = nil
            }
            do {
                guard VZVirtualMachine.isSupported else { throw Failure("Virtualisation indisponible sur ce Mac.") }
                let downloads = try files.url(for: .downloadsDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
                let output = downloads.appendingPathComponent("Pontis/ARM64-" + String(UUID().uuidString.prefix(8)))
                try files.createDirectory(at: output, withIntermediateDirectories: true)
                folder = output
                try files.createDirectory(at: work, withIntermediateDirectories: true)
                try await Engine.prepare(work, output)
                try Task.checkCancellation()
                phase = "Démarrage de Linux…"
                let machine = try Engine.machine(work, output)
                vm = machine
                try await machine.start()
                let start = Date()
                func read(_ name: String) -> String? {
                    (try? String(contentsOf: output.appendingPathComponent(name), encoding: .utf8))?
                        .trimmingCharacters(in: .whitespacesAndNewlines)
                }
                while machine.state == .running {
                    try await Task.sleep(for: .seconds(1))
                    if let value = read("progres").flatMap({ Double($0) }) {
                        progress = max(progress ?? 0, min(value / 100, 1))
                    }
                    if let step = read("phase") { phase = step + "…" }
                    else if Date().timeIntervalSince(start) > 600 { throw Failure("Linux ne répond pas. Consulte boot.log.") }
                    if Date().timeIntervalSince(start) > 10800 { throw Failure("La construction a dépassé trois heures.") }
                }
                try Task.checkCancellation()
                guard read("result") == "0" else {
                    throw Failure(read("erreur") ?? "Construction interrompue. Consulte le journal pour les détails.")
                }
                iso = try await Engine.verify(output)
                phase = "Image ARM64 vérifiée"
            } catch {
                if let vm, vm.canStop { try? await vm.stop() }
                if !Task.isCancelled { failure = error.localizedDescription }
                phase = Task.isCancelled ? "Création annulée" : "Création impossible"
            }
        }
    }

    func cancel() {
        phase = "Annulation…"
        job?.cancel()
    }
}

@main struct Pontis: App {
    @StateObject private var builder = Builder()
    var body: some Scene {
        Window("Pontis Builder", id: "builder") {
            VStack(spacing: 18) {
                if let file = Bundle.main.url(forResource: "P1-noir", withExtension: "png"),
                   let mark = NSImage(contentsOf: file) {
                    Image(nsImage: mark).renderingMode(.template).resizable()
                        .scaledToFit().frame(width: 86, height: 86).accessibilityHidden(true)
                }
                VStack(spacing: 6) {
                    Text("Pontis OS").font(.system(size: 30, weight: .semibold, design: .rounded))
                    Text(builder.phase).foregroundStyle(.secondary)
                }
                if builder.busy {
                    VStack(spacing: 6) {
                        // Sans pourcentage (téléchargement, démarrage de Linux), la barre défile.
                        ProgressView(value: builder.progress).progressViewStyle(.linear)
                        HStack {
                            Text(builder.progress.map { "\(Int($0 * 100)) %" } ?? "")
                            Spacer()
                            Text(builder.started, style: .timer)
                        }.font(.caption).monospacedDigit().foregroundStyle(.secondary)
                    }
                }
                GlassEffectContainer(spacing: 12) {
                    HStack(spacing: 12) {
                        if builder.busy {
                            Button("Annuler") { builder.cancel() }.buttonStyle(.glass)
                        } else if let iso = builder.iso {
                            Button("Afficher dans le Finder") {
                                NSWorkspace.shared.activateFileViewerSelecting([iso])
                            }.buttonStyle(.glassProminent)
                            Button { builder.start() } label: { Image(systemName: "arrow.clockwise") }
                                .buttonStyle(.glass).help("Recréer l’ISO")
                        } else {
                            Button(builder.failure == nil ? "Créer l’ISO" : "Réessayer") { builder.start() }
                                .buttonStyle(.glassProminent).keyboardShortcut(.defaultAction)
                        }
                        if let folder = builder.folder, builder.busy || builder.failure != nil {
                            Button { NSWorkspace.shared.open(folder) } label: { Image(systemName: "folder") }
                                .buttonStyle(.glass).help("Afficher les journaux")
                        }
                    }.controlSize(.large)
                }
                if let error = builder.failure {
                    Text(error).font(.callout).foregroundStyle(.secondary)
                        .multilineTextAlignment(.center).textSelection(.enabled)
                }
            }
            .padding(38).frame(width: 430).frame(minHeight: 335)
            .background {
                LinearGradient(colors: [.indigo.opacity(0.13), .clear, .cyan.opacity(0.12)],
                               startPoint: .topLeading, endPoint: .bottomTrailing).ignoresSafeArea()
            }
        }
        .windowStyle(.hiddenTitleBar)
        .windowResizability(.contentSize)
    }
}
