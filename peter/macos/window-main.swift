// A local web app in its own window (no browser tab): Chat Archive, Photo Pipeline, Blue Beard Board and Backup Pause. It is the one
// app Peter opens (one Spotlight entry each): it shows the page if the server answers, and otherwise starts the server
// and waits for it. Each copy is configured in its Info.plist (macos/install-window.sh writes it):
//   WAName      window and menu title            WAScheme    URL scheme launchers may open: <scheme>://open?port=N[&path=/x%23/route][&frame=x,y,w,h]
//   WAPort      default port                     WAPortFile  file holding the current port (optional, ~-relative)
//   WAHealth    path that answers 200 when up
//   WAStart     a helper app that starts the server (Chat Archive: its signed launcher holds Full Disk Access, so it
//               stays a separate, unindexed helper), or
//   WAStartCmd  a script that runs the server in the foreground; run here in the background, logged to
//               ~/Library/Logs/<WAName>/server.log
//   WAMenuBar   "1": menu-bar style (BR, 11 Nov 2026; Peter: "no dock icon while running in the background", "open in
//               the background and only open when I ask on the menu bar"). No Dock icon while no window shows; a Dock
//               icon (and ⌘Tab) only while a window is on screen. A login-item launch or `--background` opens no window.
//               The Dock "My Apps" folder skips it.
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
// WAHome: the page a plain open lands on instead of "/" (LB, 8 Nov 2026: The Lab opens on its live view).
// Own server only: one leading "/", same host and port. Deep links (path=) and same-page port moves are unaffected.
let homePath = setting("WAHome")
func homeURL(_ u: URL) -> URL {
    guard let h = homePath, h.hasPrefix("/"), !h.hasPrefix("//"), !h.contains("\\"),
          u.path.isEmpty || u.path == "/", u.query == nil, u.fragment == nil,
          let t = URL(string: h, relativeTo: u)?.absoluteURL, t.host == u.host, t.port == u.port else { return u }
    return t
}
// WAOrigin: an https tailnet origin (https://<name>.tailc02ac4.ts.net) the window shows instead of http://127.0.0.1:<WAPort>
// (JB, 17 Nov 2026: some YouTube videos refuse to embed, error 150, on an http://127.0.0.1 page but play from the https
// tailnet origin). The health check and server start stay on 127.0.0.1; only the default port's pages are mapped.
let shownOrigin: URL? = setting("WAOrigin").flatMap { URL(string: $0) }.flatMap {
    $0.scheme == "https" && ($0.host ?? "").hasSuffix(".tailc02ac4.ts.net") && ($0.path.isEmpty || $0.path == "/") ? $0 : nil }
func shown(_ u: URL) -> URL {
    guard let o = shownOrigin, u.host == "127.0.0.1", let p = u.port, String(p) == defaultPort,
          var c = URLComponents(url: u, resolvingAgainstBaseURL: false) else { return u }
    c.scheme = "https"; c.host = o.host; c.port = nil
    return c.url ?? u
}
let startApp = setting("WAStart").map(underHome)
let startCmd = setting("WAStartCmd").map(underHome)
// The shown name can change (Chat Archive → Attic, 29 Oct 2026); paths keep the bundle's file name.
let pathName = setting("WAPathName") ?? appName
let logFile = home.appendingPathComponent("Library/Logs/\(pathName)/server.log")
let menuBarStyle = setting("WAMenuBar") == "1"
// Glasshouse trial (AW house look r2, Peter q_ecc5dcd422f4, 18 Nov 2026): WAGlass "1" = full-size content view with a
// transparent title bar, so the real traffic lights sit on the page's glass sidebar. The page gets class rk-glass-shell
// on <html>; the top 52px of the sidebar (232px wide) drags the window. Off by default: other apps are unchanged.
let glassShell = setting("WAGlass") == "1"

final class AppDelegate: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, NSToolbarDelegate,
                         WKDownloadDelegate, WKScriptMessageHandler {
    var watches: [NSKeyValueObservation] = []
    var windows: [NSWindow] = []
    weak var lastUsed: NSWindow?      // the window Peter last focused, moved or resized: its frame is the one remembered
    // Moves macOS makes itself (displays sleeping, waking or rearranging) are not Peter's: no frame is remembered while
    // the screens sleep or for 15 s after any screen change (Peter, 13 Nov 2026: "My apps are consistently opening on
    // the wrong window – the vertical one, and so when they're half-sized, they're impossible to use").
    var screensAsleep = false
    var quietUntil = Date.distantPast
    let launchedAt = Date()
    var framedAt: Date?               // last frame= placement (the reopen guard leaves those windows alone)
    var base: URL?
    lazy var config: WKWebViewConfiguration = {
        let c = WKWebViewConfiguration()
        c.websiteDataStore = .default()              // keeps the page's own settings between launches
        // Page → shell: window.webkit.messageHandlers.native.postMessage({type: "print", title}) (CT, 8 Nov 2026)
        c.userContentController.add(self, name: "native")
        // Badges (Peter, 18 Nov 2026): window.webkit.messageHandlers.ranchBadge.postMessage("3"), and the standard
        // navigator.setAppBadge / clearAppBadge (WKWebView doesn't offer them, so they are defined here).
        c.userContentController.add(self, name: "ranchBadge")
        c.userContentController.addUserScript(WKUserScript(source: """
            (function(){var h=window.webkit&&window.webkit.messageHandlers&&window.webkit.messageHandlers.ranchBadge;if(!h)return;
            navigator.setAppBadge=function(n){h.postMessage(n===undefined?'\\u2022':(Number(n)===0?'':String(n)));return Promise.resolve();};
            navigator.clearAppBadge=function(){h.postMessage('');return Promise.resolve();};})();
            """, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        if glassShell {
            c.userContentController.addUserScript(WKUserScript(source: "document.documentElement.classList.add('rk-glass-shell');",
                                                               injectionTime: .atDocumentStart, forMainFrameOnly: true))
        }
        // The page's top bar drags the window in every app (Peter, 18 Nov 2026: "Let's make any part of this
        // click-and-dragable"; "Not just Nightstand, all apps should work that way (top "bar" is draggable)").
        // The page reports its top bar's height (first of [data-rk-drag-bar], .rk-topbar, header, .topbar, .toolbar
        // touching the top, full-ish width, 24–90px tall; glass shell: at least 52) and where its clickable things sit
        // inside it; the drag strip covers that band and lets clicks through on those spots.
        c.userContentController.add(self, name: "rkDragHoles")
        c.userContentController.addUserScript(WKUserScript(source: """
            (function(){var h=window.webkit.messageHandlers.rkDragHoles,q=0,last='',G=\(glassShell ? 52 : 0);
            var B='[data-rk-drag-bar],.rk-topbar,header,.topbar,.toolbar,.top-bar,.app-header';
            var S='a,button,input,select,textarea,label,summary,[role=button],[role=tab],[role=link],[role=search],[onclick],[tabindex]:not([tabindex="-1"]),[contenteditable=""],[contenteditable=true],[data-no-drag]';
            function bar(){var hh=G,l=document.querySelectorAll(B);for(var i=0;i<l.length;i++){var b=l[i].getBoundingClientRect();
            if(b.top<=1&&b.bottom>0&&b.height>=24&&b.height<=90&&b.width>=innerWidth*0.5){hh=Math.max(hh,b.bottom);break;}}return hh;}
            function send(){q=0;var H=bar(),r=[];if(H>0)document.querySelectorAll(S).forEach(function(e){var b=e.getBoundingClientRect();
            if(b.width>0&&b.height>0&&b.top<H&&b.bottom>0)r.push([b.left-2,b.top-2,b.width+4,b.height+4]);});
            var s=JSON.stringify([H,r]);if(s!==last){last=s;h.postMessage({h:H,holes:r});}}
            function soon(){if(!q)q=requestAnimationFrame(send);}
            addEventListener('DOMContentLoaded',function(){send();new MutationObserver(soon).observe(document.documentElement,{subtree:true,childList:true,attributes:true});});
            addEventListener('load',soon);addEventListener('resize',soon);addEventListener('scroll',soon,true);})();
            """, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        return c
    }()

    func applicationWillFinishLaunching(_ n: Notification) {
        // Installed before launch finishes, so the <scheme>://open?… event that launched the app isn't lost
        // (a cold start used to land on the home page; GC/AT, 5 Nov 2026).
        NSAppleEventManager.shared().setEventHandler(self, andSelector: #selector(handleURL(_:reply:)),
                                                     forEventClass: AEEventClass(kInternetEventClass),
                                                     andEventID: AEEventID(kAEGetURL))
    }

    func applicationDidFinishLaunching(_ n: Notification) {
        buildMenu()
        watchDockPrefs()
        watchHitchingPost()
        watchBadgeRequests()
        let nc = NSWorkspace.shared.notificationCenter
        nc.addObserver(forName: NSWorkspace.screensDidSleepNotification, object: nil, queue: .main) { [weak self] _ in
            self?.screensAsleep = true }
        nc.addObserver(forName: NSWorkspace.screensDidWakeNotification, object: nil, queue: .main) { [weak self] _ in
            self?.screensAsleep = false; self?.quietUntil = Date().addingTimeInterval(15) }
        NotificationCenter.default.addObserver(forName: NSApplication.didChangeScreenParametersNotification, object: nil,
                                               queue: .main) { [weak self] _ in self?.quietUntil = Date().addingTimeInterval(15) }
        // ⌘F finds in the page, like Chrome, and the page can't block it (Peter, 9 Nov 2026: "Every app should let me
        // hit command + F to search the page ... I hate it when that's blocked"). ⌘G / ⇧⌘G: next / previous.
        NSEvent.addLocalMonitorForEvents(matching: .keyDown) { e in
            let mods = e.modifierFlags.intersection([.command, .shift, .option, .control])
            // ⌃⌘(⇧) + arrow (NS, 9 Nov 2026, Peter: "Command + control + left or right gives me an error buzz, and takes
            // a second … It should be instant with no error."): AppKit beeps on it as an unhandled key equivalent after
            // WebKit's round trip. Take it here and hand the page the same keydown at once.
            let arrows: [UInt16: String] = [123: "ArrowLeft", 124: "ArrowRight", 125: "ArrowDown", 126: "ArrowUp"]
            if mods == [.command, .control] || mods == [.command, .control, .shift], let key = arrows[e.keyCode],
               let wv = e.window?.contentView as? WKWebView {
                let shift = mods.contains(.shift) ? "true" : "false"
                wv.evaluateJavaScript("(document.activeElement||document.body).dispatchEvent(new KeyboardEvent('keydown'," +
                    "{key:'\(key)',code:'\(key)',ctrlKey:true,metaKey:true,shiftKey:\(shift),bubbles:true,cancelable:true}))")
                return nil
            }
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
        // Menu-bar style: a login-item launch or `--background` (Boardroom's launch agent) stays windowless.
        let ev = NSAppleEventManager.shared().currentAppleEvent
        let quiet = menuBarStyle && (CommandLine.arguments.contains("--background")
            || ev?.paramDescriptor(forKeyword: keyAEPropData)?.enumCodeValue == keyAELaunchedAsLogInItem)
        if menuBarStyle {
            for n in [NSWindow.didBecomeKeyNotification, NSWindow.didChangeOcclusionStateNotification] {
                NotificationCenter.default.addObserver(forName: n, object: nil, queue: .main) { [weak self] _ in self?.syncPolicy() }
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) {     // a URL event at launch arrives first
            if self.windows.isEmpty && !quiet { self.openFromPortFile() }
        }
    }

    @objc func handleURL(_ event: NSAppleEventDescriptor, reply: NSAppleEventDescriptor) {
        guard let s = event.paramDescriptor(forKeyword: keyDirectObject)?.stringValue,
              let comps = URLComponents(string: s), comps.scheme == setting("WAScheme"), comps.host == "open",
              let port = comps.queryItems?.first(where: { $0.name == "port" })?.value,
              let pn = Int(port), (1...65535).contains(pn) else { return }
        // Only this app's own server: its default port or the one its port file names (Codex kit review, 6 Nov 2026).
        let filePort = portFile.flatMap { try? String(contentsOf: $0, encoding: .utf8) }?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        guard port == defaultPort || port == filePort else { return }
        let root = shown(URL(string: "http://127.0.0.1:\(port)/")!)
        // Optional frame=x,y,w,h in Cocoa global screen points (GC, 5 Nov 2026: the Stream Deck diary button puts
        // Clocktower and Nightstand side by side). Ignored unless it lands on a screen.
        let frame: NSRect? = {
            guard let f = comps.queryItems?.first(where: { $0.name == "frame" })?.value else { return nil }
            let n = f.split(separator: ",").compactMap { Double($0.trimmingCharacters(in: .whitespaces)) }
            guard n.count == 4, n[2] >= 200, n[3] >= 150 else { return nil }
            let r = NSRect(x: n[0], y: n[1], width: n[2], height: n[3])
            return NSScreen.screens.contains { $0.frame.intersects(r) } ? r : nil
        }()
        defer {
            if let frame, let w = (windows.first { $0.isKeyWindow } ?? windows.first) { framedAt = Date(); w.setFrame(frame, display: true) }
        }
        // Optional path=<percent-encoded path, may hold a #hash> (GC, 5 Nov 2026: the Stream Deck diary button opens a
        // given day). Only this server: it must start with one "/", and the result must still be 127.0.0.1 on that port.
        guard let path = comps.queryItems?.first(where: { $0.name == "path" })?.value, !path.isEmpty else { return show(root) }
        guard path.hasPrefix("/"), !path.hasPrefix("//"), !path.contains("\\"),
              let target = URL(string: "http://127.0.0.1:\(port)\(path)"),
              target.scheme == "http", target.host == "127.0.0.1", target.port == Int(port),
              target.user == nil, target.password == nil else { return show(root) }
        if windows.isEmpty {                             // cold start: open straight on the page, never the home page
            base = root
            newWindow(shown(target))
            NSApp.activate(ignoringOtherApps: true)
            return
        }
        if base != root { show(root) }                   // same port bookkeeping as a plain open
        if let wv = (windows.first { $0.isKeyWindow } ?? windows.first)?.contentView as? WKWebView {
            wv.load(URLRequest(url: shown(target)))
            wv.window?.makeKeyAndOrderFront(nil)
        } else {
            newWindow(shown(target))
        }
        NSApp.activate(ignoringOtherApps: true)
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
            DispatchQueue.main.async { done((resp as? HTTPURLResponse)?.statusCode == 200 ? shown(url) : nil) }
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
                var target = homeURL(url)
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
    func newWindow(_ url: URL?, configuration: WKWebViewConfiguration? = nil, tabbed: Bool = true) -> WKWebView {
        let wv = WKWebView(frame: .zero, configuration: configuration ?? config)
        wv.navigationDelegate = self
        wv.uiDelegate = self
        wv.allowsBackForwardNavigationGestures = true
        wv.setValue(false, forKey: "drawsBackground")
        let w = QuietWindow(contentRect: NSRect(x: 0, y: 0, width: 1280, height: 860),
                         styleMask: glassShell ? [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView]
                                               : [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        w.title = appName
        w.contentView = wv
        if glassShell {
            w.titlebarAppearsTransparent = true
            w.titleVisibility = .hidden
            w.toolbar = NSToolbar(identifier: "glass")    // empty: only sets the 52px bar height the lights centre in
            w.toolbarStyle = .unified
        }
        let strip = DragStrip(frame: .zero)               // the page's top bar drags the window (every app)
        wv.addSubview(strip)
        strip.setBarHeight(glassShell ? 52 : 0)
        let bar = NSToolbar(identifier: "nav")         // Back / Forward in the title bar
        bar.delegate = self
        bar.displayMode = .iconOnly
        if !glassShell {
            w.toolbar = bar
            w.toolbarStyle = .unifiedCompact
        }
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
        w.tabbingMode = tabbed ? .preferred : .disallowed   // sized popups are their own windows (WR, 17 Nov 2026)
        // One remembered frame per app, written by whichever window Peter last focused, moved or resized, and again
        // at quit (Peter, 13 Nov 2026, q_6fff06884203: "Wherever I last left it"). Was: only the first window
        // autosaved, so work in a second window, or after closing the first, was never remembered.
        var placed: NSRect? = nil
        if windows.isEmpty {
            if !w.setFrameUsingName(frameName) || !usable(w.frame) { w.setFrame(defaultFrame(w), display: false) }
            placed = w.frame
        } else if let last = windows.last {
            w.setFrameOrigin(NSPoint(x: last.frame.minX + 24, y: last.frame.minY - 24))
        }
        for n in [NSWindow.didMoveNotification, NSWindow.didResizeNotification, NSWindow.didBecomeKeyNotification] {
            NotificationCenter.default.addObserver(forName: n, object: w, queue: .main) { [weak self, weak w] _ in
                guard let self, let w else { return }
                self.lastUsed = w
                self.rememberFrame(w)
            }
        }
        NotificationCenter.default.addObserver(forName: NSWindow.willCloseNotification, object: w, queue: .main) {
            [weak self] _ in self?.windows.removeAll { $0 === w }; DispatchQueue.main.async { self?.syncPolicy() }
        }
        windows.append(w)
        if let url { wv.load(URLRequest(url: homeURL(url))) }
        w.makeKeyAndOrderFront(nil)
        // Put it back if macOS shunts it to another screen as it opens (Peter, 17 Nov 2026: Nightstand "closed on
        // lower monitor, opened on TV monitor" with the Work frame still saved; a saved half-screen tile seems to be
        // re-tiled onto whichever screen is active). Checked twice in the first 3 s, only while it is off the
        // remembered screen; a window placed by a frame= launch is left alone.
        if let placed {
            let home = NSScreen.screens.first { $0.frame.intersects(placed) }
            for delay in [0.7, 3.0] {
                DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak w] in
                    guard let w, w.isVisible, !w.styleMask.contains(.fullScreen), let home,
                          NSScreen.screens.contains(home), !home.frame.intersects(w.frame),
                          !(self.framedAt.map { Date().timeIntervalSince($0) < 5 } ?? false) else { return }
                    w.setFrame(placed, display: true)
                }
            }
        }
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
        if action.shouldPerformDownload { return decisionHandler(.download) }   // <a download>, incl. blob: (CT, 8 Nov 2026)
        // A file dropped where the page doesn't catch it navigates to file://…: ignore it rather than open it in
        // Preview (WA, 29 Oct 2026). A file:// link the page itself offers still opens.
        if url.isFileURL && action.navigationType != .linkActivated { return decisionHandler(.cancel) }
        let subFrame = action.targetFrame.map { !$0.isMainFrame } == true
        let localFrame = subFrame && ["127.0.0.1", "localhost"].contains(url.host ?? "")
        // embedFrame (JB, 17 Nov 2026): https embeds such as YouTube players load inside their iframe; a link the
        // user clicks inside one still opens in the default browser.
        let embedFrame = subFrame && url.scheme == "https" && action.navigationType != .linkActivated
        if isOurs(url) || localFrame || embedFrame || url.scheme == "about" || url.scheme == "blob" || url.scheme == "data" {
            // localFrame: another local app embedded in this page (Chat Archive's Inbox inside Project Status)
            decisionHandler(.allow)
        } else {
            openOutside(url)
            decisionHandler(.cancel)
        }
    }

    // Downloads (CT, 8 Nov 2026): attachments and anything the view can't show are saved, never shown as text.
    func webView(_ wv: WKWebView, decidePolicyFor response: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        let disposition = (response.response as? HTTPURLResponse)?.value(forHTTPHeaderField: "Content-Disposition") ?? ""
        if disposition.lowercased().hasPrefix("attachment") || !response.canShowMIMEType { return decisionHandler(.download) }
        decisionHandler(.allow)
    }
    func webView(_ wv: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) { download.delegate = self }
    func webView(_ wv: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) { download.delegate = self }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String,
                  completionHandler: @escaping (URL?) -> Void) {
        let panel = NSSavePanel()
        panel.directoryURL = home.appendingPathComponent("Downloads")
        panel.nameFieldStringValue = suggestedFilename
        panel.canCreateDirectories = true
        let done: (NSApplication.ModalResponse) -> Void = { r in
            guard r == .OK, let url = panel.url else { return completionHandler(nil) }
            try? FileManager.default.removeItem(at: url)   // the panel already asked about replacing it
            completionHandler(url)
        }
        if let w = download.webView?.window ?? NSApp.keyWindow { panel.beginSheetModal(for: w, completionHandler: done) }
        else { done(panel.runModal()) }
    }
    func download(_ download: WKDownload, didFailWithError error: Error, resumeData: Data?) {
        let a = NSAlert(); a.messageText = "Download failed"; a.informativeText = error.localizedDescription; a.runModal()
    }

    // Printing (CT, 8 Nov 2026): {type: "print", title} opens the print panel, which has Save as PDF.
    // Camera/mic (GY, 9 Nov 2026: grant once, not on every load): our own page, main frame only.
    func webView(_ w: WKWebView, requestMediaCapturePermissionFor origin: WKSecurityOrigin, initiatedByFrame frame: WKFrameInfo,
                 type: WKMediaCaptureType, decisionHandler: @escaping (WKPermissionDecision) -> Void) {
        var c = URLComponents(); c.scheme = origin.protocol; c.host = origin.host; if origin.port != 0 { c.port = origin.port }
        decisionHandler(frame.isMainFrame && isOurs(c.url) ? .grant : .prompt)
    }

    // Keep awake (Peter, 9 Nov 2026: "anything that's going to take 5+ minutes should auto-keep-the-screen on"):
    // {type: "keepAwake", job, on} holds a display-sleep assertion while any named job is on.
    var awakeJobs = Set<String>()
    var awakeActivity: NSObjectProtocol?
    func keepAwake(_ m: [String: Any]) {
        let job = String((m["job"] as? String ?? "job").prefix(40))
        if m["on"] as? Bool ?? true { awakeJobs.insert(job) } else { awakeJobs.remove(job) }
        if awakeJobs.isEmpty, let a = awakeActivity { ProcessInfo.processInfo.endActivity(a); awakeActivity = nil }
        else if !awakeJobs.isEmpty && awakeActivity == nil {
            awakeActivity = ProcessInfo.processInfo.beginActivity(options: [.idleDisplaySleepDisabled, .userInitiated],
                                                                  reason: "Long job running")
        }
    }

    // Badge: shown on our own Dock tile (when we have one) and announced to Hitching Post, which draws it on its icon.
    // Protocol: README "Hitching Post badges".
    var badgeLabel = ""
    func setBadge(_ s: String) {
        badgeLabel = String(s.trimmingCharacters(in: .whitespaces).prefix(6))
        NSApp.dockTile.badgeLabel = badgeLabel.isEmpty ? nil : badgeLabel
        postBadge()
    }
    func postBadge() {
        DistributedNotificationCenter.default().postNotificationName(
            NSNotification.Name("blue.beard.hitching-post.badge"), object: Bundle.main.bundleIdentifier,
            userInfo: ["label": badgeLabel], deliverImmediately: true)
    }
    func watchBadgeRequests() {
        DistributedNotificationCenter.default().addObserver(forName: NSNotification.Name("blue.beard.hitching-post.badge-request"),
                                                            object: nil, queue: .main) { [weak self] _ in self?.postBadge() }
    }

    func userContentController(_ ucc: WKUserContentController, didReceive message: WKScriptMessage) {
        if message.name == "rkDragHoles" {
            guard let wv = message.webView, let m = message.body as? [String: Any],
                  let h = (m["h"] as? NSNumber)?.doubleValue, let list = m["holes"] as? [[NSNumber]] else { return }
            let holes = list.compactMap { a in a.count == 4 ? CGRect(x: a[0].doubleValue, y: a[1].doubleValue,
                                                                    width: a[2].doubleValue, height: a[3].doubleValue) : nil }
            for case let s as DragStrip in wv.subviews { s.holes = holes; s.setBarHeight(CGFloat(h) * wv.pageZoom) }
            return
        }
        if message.name == "ranchBadge" {
            let b = message.body
            if let s = b as? String { setBadge(s) } else if let n = b as? NSNumber { setBadge(n.intValue == 0 ? "" : n.stringValue) }
            return
        }
        if let m = message.body as? [String: Any], m["type"] as? String == "badge" { setBadge((m["label"] as? String) ?? ""); return }
        if let m = message.body as? [String: Any], m["type"] as? String == "keepAwake" { return keepAwake(m) }
        if let m = message.body as? [String: Any], m["type"] as? String == "showInDock" {
            if let on = m["on"] as? Bool { setShowInDock(on) } else { tellPagesDockPrefs() }   // no `on`: just report
            return
        }
        guard let m = message.body as? [String: Any], m["type"] as? String == "print",
              let wv = message.webView, let w = wv.window else { return }
        let info = NSPrintInfo.shared.copy() as! NSPrintInfo
        info.horizontalPagination = .fit; info.verticalPagination = .automatic
        info.isHorizontallyCentered = false; info.isVerticallyCentered = false
        let op = wv.printOperation(with: info)
        if let t = m["title"] as? String, !t.isEmpty { op.jobTitle = t }   // also the default PDF file name
        op.showsPrintPanel = true; op.showsProgressPanel = true
        op.view?.frame = wv.bounds
        op.runModal(for: w, delegate: nil, didRun: nil, contextInfo: nil)
    }

    func webView(_ wv: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView? {
        guard let url = action.request.url else { return nil }
        guard isOurs(url) else { openOutside(url); return nil }
        // target=_blank and window.open on our own pages; a sized popup is its own window, not a tab, so Peter can
        // move it to another monitor (WR, 17 Nov 2026).
        let sized = windowFeatures.width != nil || windowFeatures.height != nil
        let v = newWindow(nil, configuration: configuration, tabbed: !sized)
        // window.open(url, name, 'popup,width=…,height=…') gets that content size, centred on the opener's window
        // (WR, 17 Nov 2026: Workroom's floating checklist window).
        if let w = v.window, let width = windowFeatures.width?.doubleValue, let height = windowFeatures.height?.doubleValue {
            let parent = wv.window?.frame ?? w.frame
            w.setContentSize(NSSize(width: max(width, 200), height: max(height, 150)))
            w.setFrameOrigin(NSPoint(x: parent.midX - w.frame.width / 2, y: parent.midY - w.frame.height / 2))
        }
        return v
    }

    // window.close() from a page closes its window (WR, 17 Nov 2026). WebKit only allows it for script-opened windows.
    func webViewDidClose(_ wv: WKWebView) { wv.window?.close() }

    // Only web and mail links leave the app (CH, 9 Nov 2026): a page can't hand other schemes (file:, custom app
    // schemes) to NSWorkspace. file:// links the page offers still go through decidePolicyFor's own rule above.
    func openOutside(_ url: URL) {
        guard let s = url.scheme?.lowercased(), ["http", "https", "mailto"].contains(s) || url.isFileURL else { return }
        NSWorkspace.shared.open(url)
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
            else { NSApp.unhide(nil); self.windows.first?.makeKeyAndOrderFront(nil); NSApp.activate(ignoringOtherApps: true) }
        }
        return true
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ app: NSApplication) -> Bool { false }

    var frameName: String { "\(appName) main" }

    /// Save a window's frame as the app's one remembered frame (skips minimised, full-screen and hidden windows).
    func rememberFrame(_ w: NSWindow) {
        // Only Peter's own moves count: the app must be frontmost (his drags and tiling act on the frontmost app;
        // macOS shoves background windows), and nothing is remembered in the first 2 minutes after launch, while
        // displays settle after a login. Peter, 15 Nov 2026: Bindery and Clocktower reopened on the TV Monitor after a
        // reboot "despite last being on Work Monitor"; all three apps saved a TV frame at once, 66 s after launch.
        guard NSApp.isActive, Date() >= launchedAt.addingTimeInterval(120) else { return }
        guard w.isVisible, !w.isMiniaturized, !w.styleMask.contains(.fullScreen),
              !screensAsleep, Date() >= quietUntil, usable(w.frame) else { return }
        w.saveFrame(usingName: frameName)
    }

    /// A frame worth reopening at: mostly on a screen that exists now and at least 700 x 400 points. A half-tile of
    /// the vertical monitor (540 wide) is not (Peter, 13 Nov 2026).
    func usable(_ r: NSRect) -> Bool {
        guard r.width >= 700, r.height >= 400 else { return false }
        return NSScreen.screens.contains { s in
            let i = s.visibleFrame.intersection(r); return i.width * i.height >= 0.5 * r.width * r.height }
    }

    /// No usable remembered frame: 1280 x 900 (or smaller to fit), centred on the menu-bar screen.
    func defaultFrame(_ w: NSWindow) -> NSRect {
        let v = (NSScreen.screens.first ?? NSScreen.main!).visibleFrame   // the menu-bar screen
        let size = NSSize(width: min(1280, v.width - 40), height: min(900, v.height - 40))
        return NSRect(x: v.midX - size.width / 2, y: v.midY - size.height / 2, width: size.width, height: size.height)
    }

    func applicationWillTerminate(_ n: Notification) {
        if let w = lastUsed ?? windows.first(where: { $0.isVisible }) { rememberFrame(w) }
        UserDefaults.standard.synchronize()
    }

    /// Hitching Post (Peter's second dock) running: house apps keep out of the normal Dock (Peter, 18 Nov 2026: "while
    /// that dock is running, no longer show in my normal dock"). Detected from NSWorkspace's running apps; the bundle
    /// id is read from the installed app's Info.plist.
    static let hitchingPostID: String = {
        let p = "/Applications/Hitching Post.app/Contents/Info.plist"
        return ((NSDictionary(contentsOfFile: p) as? [String: Any])?["CFBundleIdentifier"] as? String) ?? "blue.beard.hitching-post"
    }()
    var hitchingPostRunning = false
    func watchHitchingPost() {
        let id = AppDelegate.hitchingPostID
        hitchingPostRunning = !NSRunningApplication.runningApplications(withBundleIdentifier: id).isEmpty
        let nc = NSWorkspace.shared.notificationCenter
        for (name, up) in [(NSWorkspace.didLaunchApplicationNotification, true), (NSWorkspace.didTerminateApplicationNotification, false)] {
            nc.addObserver(forName: name, object: nil, queue: .main) { [weak self] n in
                guard let a = n.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication,
                      a.bundleIdentifier == id else { return }
                self?.hitchingPostRunning = up
                self?.syncPolicy()
            }
        }
        syncPolicy()
    }

    // "Show in Dock?" (Peter, 18 Nov 2026): a per-app exception to the hide-while-Hitching-Post-runs rule. The store is
    // owned by Hitching Post (~/Library/Application Support/hitching-post/show-in-dock.json, {bundleId: true}); it posts
    // blue.beard.hitching-post.dock-prefs when it changes. Page bridge: {type:'showInDock'} asks, {type:'showInDock', on}
    // sets; the answer comes back as a 'ranch-dock-prefs' event on window (detail {on}).
    static let showStoreURL = URL(fileURLWithPath: NSHomeDirectory() + "/Library/Application Support/hitching-post/show-in-dock.json")
    var showInDock = false
    static func readShowStore() -> [String: Bool] {
        guard let d = try? Data(contentsOf: showStoreURL), let o = try? JSONSerialization.jsonObject(with: d) as? [String: Bool] else { return [:] }
        return o
    }
    func loadShowInDock() {
        showInDock = AppDelegate.readShowStore()[Bundle.main.bundleIdentifier ?? ""] == true
    }
    func watchDockPrefs() {
        loadShowInDock()
        DistributedNotificationCenter.default().addObserver(forName: NSNotification.Name("blue.beard.hitching-post.dock-prefs"),
                                                            object: nil, queue: .main) { [weak self] _ in self?.dockPrefsChanged() }
    }
    func dockPrefsChanged() {
        loadShowInDock()
        syncPolicy()
        tellPagesDockPrefs()
    }
    func webViews(in v: NSView?) -> [WKWebView] {
        guard let v = v else { return [] }
        return (v as? WKWebView).map { [$0] } ?? v.subviews.flatMap { webViews(in: $0) }
    }
    func tellPagesDockPrefs() {
        let js = "window.dispatchEvent(new CustomEvent('ranch-dock-prefs',{detail:{on:\(showInDock)}}))"
        for w in windows { for wv in webViews(in: w.contentView) { wv.evaluateJavaScript(js, completionHandler: nil) } }
    }
    func setShowInDock(_ on: Bool) {
        guard let id = Bundle.main.bundleIdentifier else { return }
        showInDock = on; syncPolicy(); tellPagesDockPrefs()
        var req = URLRequest(url: URL(string: "http://127.0.0.1:42640/api/show-in-dock?name=\(id)&on=\(on ? 1 : 0)")!, timeoutInterval: 3)
        req.httpMethod = "POST"
        URLSession.shared.dataTask(with: req) { [weak self] _, resp, err in
            guard err != nil || (resp as? HTTPURLResponse)?.statusCode != 200 else { return }
            DispatchQueue.main.async { self?.writeShowStoreDirectly(id, on) }   // Hitching Post isn't running: update the store ourselves
        }.resume()
    }
    func writeShowStoreDirectly(_ id: String, _ on: Bool) {
        var s = AppDelegate.readShowStore()
        if on { s[id] = true } else { s.removeValue(forKey: id) }
        try? FileManager.default.createDirectory(at: AppDelegate.showStoreURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        if let d = try? JSONSerialization.data(withJSONObject: s, options: [.prettyPrinted, .sortedKeys]) { try? d.write(to: AppDelegate.showStoreURL, options: .atomic) }
        DistributedNotificationCenter.default().postNotificationName(NSNotification.Name("blue.beard.hitching-post.dock-prefs"),
                                                                     object: nil, userInfo: nil, deliverImmediately: true)
    }

    /// Dock icon (and ⌘Tab) policy: regular normally; accessory while Hitching Post runs (unless Show in Dock is on); menu-bar style apps are
    /// accessory until one of our windows is on screen.
    func syncPolicy() {
        let shown = windows.contains { $0.isVisible }
        let regular = (!hitchingPostRunning || showInDock) && (!menuBarStyle || shown)
        let want: NSApplication.ActivationPolicy = regular ? .regular : .accessory
        guard NSApp.activationPolicy() != want else { return }
        NSApp.setActivationPolicy(want)
        // A policy switch can drop the window behind others: bring it back. NSApp.mainMenu still exists in accessory
        // mode, so ⌘C/V/X/A/Z, ⌘Q and ⌘W keep routing to the key window.
        if shown {
            DispatchQueue.main.async {
                NSApp.activate(ignoringOtherApps: true)
                (self.lastUsed ?? self.windows.first(where: { $0.isVisible }))?.makeKeyAndOrderFront(nil)
            }
        }
    }

    // ⌘W (Peter, 9 Nov 2026: "command + W should hide an app's front window and hide it from alt-tab, but keep it in
    // dock and keep it accessible when needed"). An extra window or tab closes as usual; the last one is only
    // ordered out, so the page keeps its state, the app stays in the Dock, and AltTab (Beard fork) stops listing it.
    // A Dock click (applicationShouldHandleReopen) brings the same window back.
    @objc func closeOrHide(_ s: Any?) {
        guard let w = NSApp.keyWindow ?? NSApp.mainWindow else { return }
        let visible = windows.filter { $0.isVisible }
        if (w.tabbedWindows?.count ?? 1) > 1 || visible.count > 1 || !windows.contains(where: { $0 === w }) {
            w.performClose(s)
        } else {
            w.orderOut(s)
            NSApp.hide(nil)   // hand focus back to the previous app, as closing the last window would
            syncPolicy()      // menu-bar style: the Dock icon goes with the window
        }
    }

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
        item(file, "Close Window", #selector(AppDelegate.closeOrHide(_:)), "w")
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

// MARK: no error chime on keys
/// A key the page handled but didn't preventDefault() on (or handled on keyup) comes back from WebKit unhandled, walks the
/// responder chain, and AppKit's last stop beeps. Working shortcuts chimed in several apps (Peter, 11 Nov 2026: "Several
/// apps have now had working keyboard shortcuts return a chime sound, let's try to nip that in the bud"). Keys never beep
/// in these windows; other unhandled actions still go to AppKit as before.
/// Glasshouse: the strip over the window's whole top 52px; drags the window, double-click zooms. Clicks over the page's
/// buttons, links and fields there (`holes`, in CSS px from the page's top-left, sent by the page) go through to the page.
final class DragStrip: NSView {
    var holes: [CGRect] = []
    /// Pins the strip to the top of its web view at the given height in points (0 = no strip).
    func setBarHeight(_ h: CGFloat) {
        guard let sv = superview else { return }
        let hh = max(0, min(h, 120)), b = sv.bounds
        isHidden = hh < 1
        frame = NSRect(x: 0, y: sv.isFlipped ? 0 : b.height - hh, width: b.width, height: hh)
        autoresizingMask = sv.isFlipped ? [.width, .maxYMargin] : [.width, .minYMargin]
    }
    override var mouseDownCanMoveWindow: Bool { true }
    override func hitTest(_ p: NSPoint) -> NSView? {
        guard !isHidden, let sv = superview, frame.contains(p) else { return nil }
        let l = convert(p, from: sv)
        let z = max((sv as? WKWebView)?.pageZoom ?? 1, 0.1)
        let css = CGPoint(x: l.x / z, y: (isFlipped ? l.y : bounds.height - l.y) / z)
        return holes.contains { $0.contains(css) } ? nil : self
    }
    override func rightMouseDown(with e: NSEvent) { superview?.rightMouseDown(with: e) }
    override func mouseDown(with e: NSEvent) {
        if e.clickCount == 2 { window?.performZoom(nil) } else { window?.performDrag(with: e) }
    }
}

final class QuietWindow: NSWindow {
    override func noResponder(for eventSelector: Selector) {
        if eventSelector == #selector(NSResponder.keyDown(with:)) { return }
        super.noResponder(for: eventSelector)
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
app.setActivationPolicy(menuBarStyle ? .accessory : .regular)   // WAMenuBar: no Dock icon until a window shows
app.run()
