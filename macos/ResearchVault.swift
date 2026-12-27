import AppKit
import WebKit

final class VaultApp: NSObject, NSApplicationDelegate, WKNavigationDelegate {
    private var window: NSWindow!
    private var web: WKWebView!
    private var server: Process?
    private var origin: URL?
    private let output = Pipe()

    func applicationDidFinishLaunching(_ notification: Notification) {
        let menu = NSMenu()
        let item = NSMenuItem()
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "Quit Research Vault Atlas", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        item.submenu = appMenu
        menu.addItem(item)
        NSApp.mainMenu = menu

        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1160, height: 780),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable],
                          backing: .buffered, defer: false)
        window.title = "Research Vault Atlas"
        window.minSize = NSSize(width: 640, height: 480)
        web = WKWebView(frame: .zero)
        web.navigationDelegate = self
        window.contentView = web
        window.center()
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)

        guard let resources = Bundle.main.resourceURL?.appendingPathComponent("vault") else {
            fail("Application resources are unavailable."); return
        }
        let process = Process()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        process.arguments = ["python3", "-B", resources.appendingPathComponent("server.py").path, "--port", "0"]
        process.environment = ["PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                               "HOME": NSHomeDirectory()]
        process.standardOutput = output
        process.standardError = FileHandle.nullDevice
        output.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { handle.readabilityHandler = nil; return }
            guard let line = String(data: data, encoding: .utf8),
                  let address = line.split(separator: " ").last,
                  let url = URL(string: String(address).trimmingCharacters(in: .whitespacesAndNewlines)),
                  url.scheme == "http", url.host == "127.0.0.1", url.port != nil else { return }
            DispatchQueue.main.async {
                self?.origin = url
                self?.web.load(URLRequest(url: url))
            }
        }
        do {
            try process.run()
            server = process
            process.terminationHandler = { [weak self] _ in
                DispatchQueue.main.async {
                    if !NSApp.isActive && self?.window == nil { return }
                    if self?.origin == nil { self?.fail("Python 3 with SQLite FTS5 is required. Install it and reopen the app.") }
                }
            }
        } catch { fail("Unable to start Python 3.") }
    }
    private func fail(_ message: String) {
        let alert = NSAlert()
        alert.messageText = "Research Vault could not start"
        alert.informativeText = message
        alert.runModal()
        NSApp.terminate(nil)
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
    func applicationWillTerminate(_ notification: Notification) {
        output.fileHandleForReading.readabilityHandler = nil
        if let server = server, server.isRunning { server.terminate() }
    }
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { decisionHandler(.cancel); return }
        if url.scheme == "http", url.host == "127.0.0.1", url.port == origin?.port {
            decisionHandler(.allow)
        } else {
            if action.navigationType == .linkActivated, ["http", "https"].contains(url.scheme ?? "") {
                NSWorkspace.shared.open(url)
            }
            decisionHandler(.cancel)
        }
    }
}
@main
struct ResearchVaultMain {
    static func main() {
        let app = NSApplication.shared
        let delegate = VaultApp()
        app.setActivationPolicy(.regular)
        app.delegate = delegate
        withExtendedLifetime(delegate) { app.run() }
    }
}
