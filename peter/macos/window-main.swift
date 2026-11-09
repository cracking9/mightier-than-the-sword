// A local web app in its own window (no browser tab): Chat Archive, Photo Pipeline, Blue Beard Board and Backup Pause. It is the one
// app Peter opens (one Spotlight entry each): it shows the page if the server answers, and otherwise starts the server
// and waits for it. Each copy is configured in its Info.plist (macos/install-window.sh writes it):
//   WAName      window and menu title            WAScheme    URL scheme launchers may open: <scheme>://open?port=N
//   WAPort      default port                     WAPortFile  file holding the current port (optional, ~-relative)
//   WAHealth    path that answers 200 when up
//   WAStart     a helper app that starts the server (Chat Archive: its signed launcher holds Full Disk Access, so it
//               stays a separate, unindexed helper), or
//   WAStartCmd  a script that runs the server in the foreground; run here in the background, logged to
//               ~/Library/Logs/<WAName>/server.log
// Links to other sites open in the default browser.
import AppKit
import WebKit

let home = FileManager.default.homeDirectoryForCurrentUser
let info = Bundle.main.infoDictionary ?? [:]
func setting(_ k: String) -> String? { (info[k] as? String).flatMap { $0.isEmpty ? nil : $0 } }
func underHome(_ p: String) -> URL { p.hasPrefix("/") ? URL(fileURLWithPath: p) : home.appendingPathComponent(p) }
let appName = setting("WAName") ?? "Chat Archive"
let portFile = setting("WAPortFile").map(underHome)
let defaultPort = setting("WAPort")
let healthPath = setting("WAHealth") ?? "api/stats"
let startApp = setting("WAStart").map(underHome)
let startCmd = setting("WAStartCmd").map(underHome)
let logFile = home.appendingPathComponent("Library/Logs/\(appName)/server.log")

final class AppDelegate: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, NSToolbarDelegate {
    var watches: [NSKeyValueObservation] = []
    var windows: [NSWindow] = []
    var base: URL?
    let config: WKWebViewConfiguration = {
        let c = WKWebViewConfiguration()
        c.websiteDataStore = .default()              // keeps the page's own settings between launches
        return c
    }()

    func applicationDidFinishLaunching(_ n: Notification) {
        buildMenu()
        // ⌘F finds in the page, like Chrome, and the page can't block it (Peter, 9 Nov 2026: "Every app should let me
        // hit command + F to search the page ... I hate it when that's blocked"). ⌘G / ⇧⌘G: next / previous. From ranch-kit 62123b1.
        NSEvent.addLocalMonitorForEvents(matching: .keyDown) { e in
            let mods = e.modifierFlags.intersection([.command, .shift, .option, .control])
            guard mods == .command || mods == [.command, .shift], let w = e.window,
                  let wv = w.contentView as? WKWebView, let k = e.charactersIgnoringModifiers?.lowercased() else { return e }
            if k == "f" && mods == .command { FindBar.show(in: wv); return nil }
            if k == "g", let bar = FindBar.bar(in: wv) { bar.search(backwards: mods.contains(.shift)); return nil }
            return e
        }
        NSEvent.addLocalMonitorForEvents(matching: .otherMouseDown) { e in   // mouse side buttons: back / forward
            guard let wv = e.window?.contentView as? WKWebView else { return e }
            if e.buttonNumber == 3 { wv.goBack(); return nil }
            if e.buttonNumber == 4 { wv.goForward(); return nil }
            return e
        }
        NSAppleEventManager.shared().setEventHandler(self, andSelector: #selector(handleURL(_:reply:)),
                                                     forEventClass: AEEventClass(kInternetEventClass),
                                                     andEventID: AEEventID(kAEGetURL))
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {     // a URL event at launch arrives first
            if self.windows.isEmpty { self.openFromPortFile() }
        }
    }

    @objc func handleURL(_ event: NSAppleEventDescriptor, reply: NSAppleEventDescriptor) {
        guard let s = event.paramDescriptor(forKeyword: keyDirectObject)?.stringValue,
              let comps = URLComponents(string: s),
              let port = comps.queryItems?.first(where: { $0.name == "port" })?.value, Int(port) != nil else { return }
        show(URL(string: "http://127.0.0.1:\(port)/")!)
    }

    func currentURL() -> URL? {
        let fromFile = portFile.flatMap { try? String(contentsOf: $0, encoding: .utf8) }?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard let p = (fromFile.flatMap { Int($0) != nil ? $0 : nil }) ?? defaultPort, Int(p) != nil else { return nil }
        return URL(string: "http://127.0.0.1:\(p)/")
    }

    func check(_ done: @escaping (URL?) -> Void) {        // the server's URL if it answers, else nil
        guard let url = currentURL() else { return done(nil) }
        var req = URLRequest(url: url.appendingPathComponent(healthPath)); req.timeoutInterval = 2
        URLSession.shared.dataTask(with: req) { _, resp, _ in
            DispatchQueue.main.async { done((resp as? HTTPURLResponse)?.statusCode == 200 ? url : nil) }
        }.resume()
    }

    func openFromPortFile() {
        check { url in if let url = url { self.show(url) } else { self.startServer() } }
    }

    var starting = false
    func startServer() {
        if starting { return }
        starting = true
        if let app = startApp {
            NSWorkspace.shared.openApplication(at: app, configuration: NSWorkspace.OpenConfiguration())
        } else if let cmd = startCmd {
            try? FileManager.default.createDirectory(at: logFile.deletingLastPathComponent(), withIntermediateDirectories: true)
            let q = { (u: URL) in "'" + u.path.replacingOccurrences(of: "'", with: "'\\''") + "'" }
            let p = Process()
            p.executableURL = URL(fileURLWithPath: "/bin/bash")
            p.arguments = ["-c", "cd \(q(cmd.deletingLastPathComponent())) && /usr/bin/nohup /bin/bash \(q(cmd)) >> \(q(logFile)) 2>&1 </dev/null &"]
            try? p.run()
        }
        waitForServer(0)
    }

    func waitForServer(_ tries: Int) {   // the first start after an update can take a minute or two
        check { url in
            if let url = url {
                self.starting = false
                if self.base != url || self.windows.isEmpty { self.show(url) }
                else {                                   // same address: reload windows left on the error page
                    for w in self.windows { (w.contentView as? WKWebView)?.reload() }
                    self.windows.first?.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true)
                }
                return
            }
            if tries < 180 { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.waitForServer(tries + 1) }; return }
            self.starting = false
            let tail = (try? String(contentsOf: logFile, encoding: .utf8)).map { $0.split(separator: "\n").suffix(12).joined(separator: "\n") } ?? ""
            let a = NSAlert()
            a.messageText = "\(appName) didn't start"
            a.informativeText = tail.isEmpty ? "Nothing answered after three minutes." : "The end of its log:\n\n\(tail)"
            a.addButton(withTitle: "OK")
            if startCmd != nil { a.addButton(withTitle: "Open log") }
            if a.runModal() == .alertSecondButtonReturn { NSWorkspace.shared.open(logFile) }
        }
    }

    /// Point every open window at the server's (new) address, or open the first window.
    func show(_ url: URL) {
        let old = base
        base = url
        if !windows.isEmpty && old == url {         // already showing it (a launcher announcing the same port)
            windows.first?.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true); return
        }
        if windows.isEmpty {
            newWindow(url)
        } else {
            for w in windows {
                guard let wv = w.contentView as? WKWebView else { continue }
                var target = url
                if let cur = wv.url, let o = old, cur.host == o.host, cur.port == o.port,
                   var c = URLComponents(url: cur, resolvingAgainstBaseURL: false) {
                    c.port = url.port                    // same page (and #/route) on the new port
                    target = c.url ?? url
                }
                wv.load(URLRequest(url: target))
            }
            windows.first?.makeKeyAndOrderFront(nil)
        }
        NSApp.activate(ignoringOtherApps: true)
    }

    @discardableResult
    func newWindow(_ url: URL?, configuration: WKWebViewConfiguration? = nil) -> WKWebView {
        let wv = WKWebView(frame: .zero, configuration: configuration ?? config)
        wv.navigationDelegate = self
        wv.uiDelegate = self
        wv.allowsBackForwardNavigationGestures = true
        wv.setValue(false, forKey: "drawsBackground")
        let w = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1280, height: 860),
                         styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        w.title = appName
        w.contentView = wv
        let bar = NSToolbar(identifier: "nav")         // Back / Forward in the title bar
        bar.delegate = self
        bar.displayMode = .iconOnly
        w.toolbar = bar
        w.toolbarStyle = .unifiedCompact
        if let seg = (bar.items.first { $0.itemIdentifier == navItem })?.view as? NSSegmentedControl {
            let sync = { [weak wv, weak seg] in
                guard let wv, let seg else { return }
                seg.setEnabled(wv.canGoBack, forSegment: 0); seg.setEnabled(wv.canGoForward, forSegment: 1)
            }
            sync()
            watches.append(wv.observe(\.canGoBack) { _, _ in DispatchQueue.main.async(execute: sync) })
            watches.append(wv.observe(\.canGoForward) { _, _ in DispatchQueue.main.async(execute: sync) })
        }
        w.isReleasedWhenClosed = false
        w.tabbingMode = .preferred
        if windows.isEmpty {
            w.setFrameAutosaveName("\(appName) main")
            if !w.setFrameUsingName("\(appName) main") { w.center() }
        } else if let last = windows.last {
            w.setFrameOrigin(NSPoint(x: last.frame.minX + 24, y: last.frame.minY - 24))
        }
        NotificationCenter.default.addObserver(forName: NSWindow.willCloseNotification, object: w, queue: .main) {
            [weak self] _ in self?.windows.removeAll { $0 === w }
        }
        windows.append(w)
        if let url { wv.load(URLRequest(url: url)) }
        w.makeKeyAndOrderFront(nil)
        return wv
    }

    func isOurs(_ url: URL?) -> Bool {
        guard let url, let b = base else { return false }
        return url.host == b.host && url.port == b.port
    }

    // Links: our pages stay in the app; everything else goes to the default browser.
    func webView(_ wv: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let url = action.request.url else { return decisionHandler(.cancel) }
        // A file dropped where the page doesn't catch it navigates to file://…: ignore it rather than open it in Preview (WA, 29 Oct 2026).
        if url.isFileURL && action.navigationType != .linkActivated { return decisionHandler(.cancel) }
        let localFrame = action.targetFrame.map { !$0.isMainFrame } == true && ["127.0.0.1", "localhost"].contains(url.host ?? "")
        if isOurs(url) || localFrame || url.scheme == "about" || url.scheme == "blob" || url.scheme == "data" {
            // localFrame: another local app embedded in this page (Chat Archive's Inbox inside Project Status)
            decisionHandler(.allow)
        } else {
            NSWorkspace.shared.open(url)
            decisionHandler(.cancel)
        }
    }

    func webView(_ wv: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        guard let url = action.request.url else { return nil }
        if isOurs(url) { return newWindow(nil, configuration: configuration) }   // target=_blank on our own pages
        NSWorkspace.shared.open(url)
        return nil
    }

    func webView(_ wv: WKWebView, didFinish nav: WKNavigation!) {
        if let w = wv.window, let t = wv.title, !t.isEmpty { w.title = t }
    }

    func webView(_ wv: WKWebView, didFailProvisionalNavigation nav: WKNavigation!, withError error: Error) {
        // The server moved (Chat Archive.app restarted it): pick up the new port.
        if isOurs(wv.url) || wv.url == nil { openFromPortFile() }
    }

    // alert / confirm / prompt and file pickers, which the page uses
    func webView(_ wv: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let a = NSAlert(); a.messageText = message; a.addButton(withTitle: "OK")
        a.runModal(); completionHandler()
    }

    func webView(_ wv: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let a = NSAlert(); a.messageText = message
        a.addButton(withTitle: "OK"); a.addButton(withTitle: "Cancel")
        completionHandler(a.runModal() == .alertFirstButtonReturn)
    }

    func webView(_ wv: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String, defaultText: String?,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (String?) -> Void) {
        let a = NSAlert(); a.messageText = prompt
        let field = NSTextField(frame: NSRect(x: 0, y: 0, width: 320, height: 24))
        field.stringValue = defaultText ?? ""
        a.accessoryView = field
        a.addButton(withTitle: "OK"); a.addButton(withTitle: "Cancel")
        a.window.initialFirstResponder = field
        completionHandler(a.runModal() == .alertFirstButtonReturn ? field.stringValue : nil)
    }

    func webView(_ wv: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void) {
        let p = NSOpenPanel()
        p.allowsMultipleSelection = parameters.allowsMultipleSelection
        p.canChooseDirectories = parameters.allowsDirectories
        completionHandler(p.runModal() == .OK ? p.urls : nil)
    }

    func applicationShouldHandleReopen(_ app: NSApplication, hasVisibleWindows: Bool) -> Bool {
        // Opened again (Dock, Spotlight, Finder) while running: re-check the server every time, since it may have
        // stopped while the window stayed open; start it if it's down, otherwise show it.
        check { url in
            guard let url = url else { return self.startServer() }
            if self.windows.isEmpty || self.base != url { self.show(url) }
            else { self.windows.first?.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true) }
        }
        return true
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ app: NSApplication) -> Bool { false }

    // Menus: standard app, edit (copy/paste in fields), view (reload, zoom) and window menus.
    @objc func reload(_ s: Any?) { (NSApp.keyWindow?.contentView as? WKWebView)?.reload() }
    @objc func newWin(_ s: Any?) { if let b = base { newWindow(b) } else { openFromPortFile() } }
    let navItem = NSToolbarItem.Identifier("backForward")
    func toolbarDefaultItemIdentifiers(_ t: NSToolbar) -> [NSToolbarItem.Identifier] { [navItem, .flexibleSpace] }
    func toolbarAllowedItemIdentifiers(_ t: NSToolbar) -> [NSToolbarItem.Identifier] { [navItem, .flexibleSpace] }
    func toolbar(_ t: NSToolbar, itemForItemIdentifier id: NSToolbarItem.Identifier,
                 willBeInsertedIntoToolbar flag: Bool) -> NSToolbarItem? {
        guard id == navItem else { return nil }
        let seg = NSSegmentedControl(images: [NSImage(systemSymbolName: "chevron.left", accessibilityDescription: "Back")!,
                                              NSImage(systemSymbolName: "chevron.right", accessibilityDescription: "Forward")!],
                                     trackingMode: .momentary, target: self, action: #selector(navTapped(_:)))
        seg.segmentStyle = .separated
        seg.setToolTip("Back (⌘[)", forSegment: 0); seg.setToolTip("Forward (⌘])", forSegment: 1)
        let item = NSToolbarItem(itemIdentifier: id)
        item.view = seg; item.label = "Back/Forward"; item.isNavigational = true
        return item
    }
    @objc func navTapped(_ seg: NSSegmentedControl) {
        guard let wv = seg.window?.contentView as? WKWebView else { return }
        if seg.selectedSegment == 0 { wv.goBack() } else { wv.goForward() }
    }

    @objc func back(_ s: Any?) { (NSApp.keyWindow?.contentView as? WKWebView)?.goBack() }
    @objc func forward(_ s: Any?) { (NSApp.keyWindow?.contentView as? WKWebView)?.goForward() }
    @objc func zoomIn(_ s: Any?) { zoom(1.1) }
    @objc func zoomOut(_ s: Any?) { zoom(1 / 1.1) }
    @objc func zoomReset(_ s: Any?) { (NSApp.keyWindow?.contentView as? WKWebView)?.pageZoom = 1 }
    func zoom(_ f: CGFloat) { if let wv = NSApp.keyWindow?.contentView as? WKWebView { wv.pageZoom *= f } }
    @objc func findMenu(_ s: Any?) { if let wv = NSApp.keyWindow?.contentView as? WKWebView { FindBar.show(in: wv) } }
    @objc func openInBrowser(_ s: Any?) {
        if let u = (NSApp.keyWindow?.contentView as? WKWebView)?.url { NSWorkspace.shared.open(u) }
    }

    func buildMenu() {
        let main = NSMenu()
        func item(_ menu: NSMenu, _ title: String, _ sel: Selector?, _ key: String, _ mods: NSEvent.ModifierFlags = .command) {
            let i = NSMenuItem(title: title, action: sel, keyEquivalent: key); i.keyEquivalentModifierMask = mods
            menu.addItem(i)
        }
        let app = NSMenu(); main.addItem(withTitle: appName, action: nil, keyEquivalent: "").submenu = app
        item(app, "Hide \(appName)", #selector(NSApplication.hide(_:)), "h")
        item(app, "Quit \(appName)", #selector(NSApplication.terminate(_:)), "q")
        let file = NSMenu(title: "File"); main.addItem(withTitle: "File", action: nil, keyEquivalent: "").submenu = file
        item(file, "New Window", #selector(newWin(_:)), "n")
        item(file, "Open in Browser", #selector(openInBrowser(_:)), "o", [.command, .shift])
        item(file, "Close Window", #selector(NSWindow.performClose(_:)), "w")
        let edit = NSMenu(title: "Edit"); main.addItem(withTitle: "Edit", action: nil, keyEquivalent: "").submenu = edit
        item(edit, "Undo", Selector(("undo:")), "z")
        item(edit, "Redo", Selector(("redo:")), "z", [.command, .shift])
        edit.addItem(.separator())
        item(edit, "Cut", #selector(NSText.cut(_:)), "x")
        item(edit, "Copy", #selector(NSText.copy(_:)), "c")
        item(edit, "Paste", #selector(NSText.paste(_:)), "v")
        item(edit, "Select All", #selector(NSText.selectAll(_:)), "a")
        edit.addItem(.separator())
        item(edit, "Find…", #selector(findMenu(_:)), "f")
        let view = NSMenu(title: "View"); main.addItem(withTitle: "View", action: nil, keyEquivalent: "").submenu = view
        item(view, "Reload", #selector(reload(_:)), "r")
        item(view, "Back", #selector(back(_:)), "[")
        item(view, "Forward", #selector(forward(_:)), "]")
        view.addItem(.separator())
        item(view, "Zoom In", #selector(zoomIn(_:)), "+")
        item(view, "Zoom Out", #selector(zoomOut(_:)), "-")
        item(view, "Actual Size", #selector(zoomReset(_:)), "0")
        let win = NSMenu(title: "Window"); main.addItem(withTitle: "Window", action: nil, keyEquivalent: "").submenu = win
        item(win, "Minimize", #selector(NSWindow.performMiniaturize(_:)), "m")
        NSApp.windowsMenu = win
        NSApp.mainMenu = main
    }
}

// MARK: find in page
/// A small find bar at the window's top right: type to find (from the top), Return / ⌘G next, ⇧Return / ⇧⌘G previous,
/// Esc or ✕ closes. Uses WKWebView.find, which selects and scrolls to each match.
final class FindBar: NSVisualEffectView, NSSearchFieldDelegate {
    let field = NSSearchField()
    let status = NSTextField(labelWithString: "")
    weak var web: WKWebView?

    static func bar(in wv: WKWebView) -> FindBar? { wv.subviews.compactMap { $0 as? FindBar }.first }

    static func show(in wv: WKWebView) {
        let bar = bar(in: wv) ?? {
            let b = FindBar(web: wv)
            wv.addSubview(b)
            NSLayoutConstraint.activate([b.topAnchor.constraint(equalTo: wv.topAnchor, constant: 8),
                                         b.trailingAnchor.constraint(equalTo: wv.trailingAnchor, constant: -12)])
            return b
        }()
        wv.window?.makeFirstResponder(bar.field)
        bar.field.currentEditor()?.selectAll(nil)
    }

    init(web: WKWebView) {
        self.web = web
        super.init(frame: .zero)
        translatesAutoresizingMaskIntoConstraints = false
        material = .popover; blendingMode = .withinWindow; state = .active
        wantsLayer = true; layer?.cornerRadius = 8; layer?.borderWidth = 0.5
        layer?.borderColor = NSColor.separatorColor.cgColor
        field.placeholderString = "Find in page"; field.delegate = self; field.sendsSearchStringImmediately = true
        status.textColor = .secondaryLabelColor; status.font = .systemFont(ofSize: 11)
        func button(_ symbol: String, _ tip: String, _ sel: Selector) -> NSButton {
            let b = NSButton(image: NSImage(systemSymbolName: symbol, accessibilityDescription: tip)!, target: self, action: sel)
            b.bezelStyle = .inline; b.isBordered = false; b.toolTip = tip; return b
        }
        let stack = NSStackView(views: [field, status, button("chevron.up", "Previous (⇧⌘G)", #selector(prev)),
                                        button("chevron.down", "Next (⌘G)", #selector(next)),
                                        button("xmark", "Close (Esc)", #selector(close))])
        stack.spacing = 6; stack.edgeInsets = NSEdgeInsets(top: 6, left: 8, bottom: 6, right: 8)
        stack.translatesAutoresizingMaskIntoConstraints = false
        addSubview(stack)
        NSLayoutConstraint.activate([stack.leadingAnchor.constraint(equalTo: leadingAnchor), stack.trailingAnchor.constraint(equalTo: trailingAnchor),
                                     stack.topAnchor.constraint(equalTo: topAnchor), stack.bottomAnchor.constraint(equalTo: bottomAnchor),
                                     field.widthAnchor.constraint(equalToConstant: 220)])
    }
    required init?(coder: NSCoder) { nil }

    @objc func next() { search(backwards: false) }
    @objc func prev() { search(backwards: true) }
    @objc func close() {
        guard let wv = web else { return }
        removeFromSuperview()
        wv.window?.makeFirstResponder(wv)
    }

    func search(backwards: Bool, fromTop: Bool = false) {
        guard let wv = web else { return }
        let text = field.stringValue
        if text.isEmpty { status.stringValue = ""; return }
        let go = {
            let c = WKFindConfiguration(); c.backwards = backwards; c.wraps = true; c.caseSensitive = false
            wv.find(text, configuration: c) { [weak self] r in self?.status.stringValue = r.matchFound ? "" : "Not found" }
        }
        // Typing finds from the top of the page; Return / ⌘G go on from the current match.
        if fromTop { wv.evaluateJavaScript("window.getSelection && window.getSelection().removeAllRanges()") { _, _ in go() } }
        else { go() }
    }

    func controlTextDidChange(_ n: Notification) { search(backwards: false, fromTop: true) }
    func control(_ c: NSControl, textView: NSTextView, doCommandBy sel: Selector) -> Bool {
        if sel == #selector(NSResponder.insertNewline(_:)) {
            search(backwards: NSApp.currentEvent?.modifierFlags.contains(.shift) ?? false); return true
        }
        if sel == #selector(NSResponder.cancelOperation(_:)) { close(); return true }
        return false
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
