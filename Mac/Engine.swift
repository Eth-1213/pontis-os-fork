import Foundation
import CryptoKit
import Virtualization

struct Failure: LocalizedError {
    let message: String
    init(_ message: String) { self.message = message }
    var errorDescription: String? { message }
}

enum Engine {
    static let image = "debian-13-generic-arm64.raw"
    static let server = URL(string: "https://cloud.debian.org/images/cloud/trixie/latest/")!

    static func digest<H: HashFunction>(_ file: URL, _ algorithm: H) throws -> String {
        var hash = algorithm
        let handle = try FileHandle(forReadingFrom: file)
        defer { try? handle.close() }
        while let data = try handle.read(upToCount: 1024 * 1024), !data.isEmpty {
            try Task.checkCancellation()
            hash.update(data: data)
        }
        return hash.finalize().map { String(format: "%02x", $0) }.joined()
    }

    static func prepare(_ work: URL, _ output: URL) async throws {
        let fm = FileManager.default
        let cache = fm.urls(for: .cachesDirectory, in: .userDomainMask)[0].appendingPathComponent("PontisBuilder")
        try fm.createDirectory(at: cache, withIntermediateDirectories: true)
        let base = cache.appendingPathComponent(image)
        if !fm.fileExists(atPath: base.path) {
            let (data, _) = try await URLSession.shared.data(from: server.appendingPathComponent("SHA512SUMS"))
            let expected = String(decoding: data, as: UTF8.self).components(separatedBy: "\n")
                .first { $0.hasSuffix("  " + image) }?.prefix(128)
            var request = URLRequest(url: server.appendingPathComponent(image))
            request.timeoutInterval = 600
            let (file, response) = try await URLSession.shared.download(for: request)
            guard (response as? HTTPURLResponse)?.statusCode == 200,
                  let expected, try digest(file, SHA512()) == String(expected) else {
                throw Failure("Impossible de vérifier le téléchargement Debian.")
            }
            try fm.moveItem(at: file, to: base)
        }
        try Task.checkCancellation()
        let disk = work.appendingPathComponent("disk.raw")
        try fm.copyItem(at: base, to: disk)
        let handle = try FileHandle(forWritingTo: disk)
        try handle.truncate(atOffset: 48 * 1024 * 1024 * 1024)
        try handle.close()
        let seed = work.appendingPathComponent("seed")
        try fm.createDirectory(at: seed, withIntermediateDirectories: true)
        try "instance-id: pontis-\(UUID().uuidString)\nlocal-hostname: pontis\n"
            .write(to: seed.appendingPathComponent("meta-data"), atomically: true, encoding: .utf8)
        guard let resources = Bundle.main.resourceURL else { throw Failure("Ressources introuvables.") }
        try fm.copyItem(at: resources.appendingPathComponent("guest.sh"), to: seed.appendingPathComponent("user-data"))
        try fm.copyItem(at: resources.appendingPathComponent("sources.tar"), to: output.appendingPathComponent("sources.tar"))
        let iso = Process()
        iso.executableURL = URL(fileURLWithPath: "/usr/bin/hdiutil")
        iso.arguments = ["makehybrid", "-iso", "-joliet", "-default-volume-name", "cidata",
                         "-o", work.appendingPathComponent("seed.iso").path, seed.path]
        try iso.run()
        iso.waitUntilExit()
        guard iso.terminationStatus == 0 else { throw Failure("La préparation de Linux a échoué.") }
    }

    @MainActor static func machine(_ work: URL, _ output: URL) throws -> VZVirtualMachine {
        let config = VZVirtualMachineConfiguration()
        let available = ProcessInfo.processInfo.activeProcessorCount
        config.cpuCount = min(8, max(1, available - 2), VZVirtualMachineConfiguration.maximumAllowedCPUCount)
        config.memorySize = min(6 * 1024 * 1024 * 1024, VZVirtualMachineConfiguration.maximumAllowedMemorySize)
        let boot = VZEFIBootLoader()
        boot.variableStore = try VZEFIVariableStore(creatingVariableStoreAt: work.appendingPathComponent("efi"))
        config.bootLoader = boot
        config.storageDevices = try ["disk.raw", "seed.iso"].map { name in
            let device = try VZDiskImageStorageDeviceAttachment(url: work.appendingPathComponent(name), readOnly: name == "seed.iso")
            return VZVirtioBlockDeviceConfiguration(attachment: device)
        }
        let network = VZVirtioNetworkDeviceConfiguration()
        network.attachment = VZNATNetworkDeviceAttachment()
        config.networkDevices = [network]
        config.entropyDevices = [VZVirtioEntropyDeviceConfiguration()]
        let share = VZVirtioFileSystemDeviceConfiguration(tag: "pontis")
        share.share = VZSingleDirectoryShare(directory: VZSharedDirectory(url: output, readOnly: false))
        config.directorySharingDevices = [share]
        let serial = VZVirtioConsoleDeviceSerialPortConfiguration()
        serial.attachment = try VZFileSerialPortAttachment(url: output.appendingPathComponent("boot.log"), append: false)
        config.serialPorts = [serial]
        try config.validate()
        return VZVirtualMachine(configuration: config)
    }

    static func verify(_ output: URL) async throws -> URL {
        let iso = output.appendingPathComponent("pontis-os-arm64.iso")
        let sum = try String(contentsOf: iso.appendingPathExtension("sha256"), encoding: .utf8)
        guard try digest(iso, SHA256()) == String(sum.prefix(64)) else {
            throw Failure("L’image n’a pas passé la vérification.")
        }
        return iso
    }
}
