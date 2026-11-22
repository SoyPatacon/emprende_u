import SwiftUI
import WebKit

@main
struct EmprendeApp: App {
    var body: some Scene { WindowGroup { DirectoryView() } }
}

struct DirectoryView: UIViewRepresentable {
    static let origin = URL(string: "https://emprendeu.example")!

    func makeCoordinator() -> Coordinator { Coordinator() }
    func makeUIView(context: Context) -> WKWebView {
        let web = WKWebView()
        web.navigationDelegate = context.coordinator
        web.allowsBackForwardNavigationGestures = true
        web.load(URLRequest(url: Self.origin))
        return web
    }
    func updateUIView(_ view: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKNavigationDelegate {
        private func showRetry(_ web: WKWebView, error: Error) {
            guard (error as NSError).code != NSURLErrorCancelled,
                  let root = web.window?.rootViewController, root.presentedViewController == nil else { return }
            let alert = UIAlertController(title: "No se pudo abrir el directorio",
                                          message: "Comprueba tu conexión e inténtalo de nuevo.", preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Reintentar", style: .default) { _ in
                web.load(URLRequest(url: DirectoryView.origin))
            })
            root.present(alert, animated: true)
        }
        func webView(_ web: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            showRetry(web, error: error)
        }
        func webView(_ web: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
            showRetry(web, error: error)
        }
        func webView(_ web: WKWebView, decidePolicyFor action: WKNavigationAction,
                     decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            guard let url = action.request.url, url.scheme == "https", url.user == nil else {
                decisionHandler(.cancel); return
            }
            if url.host == DirectoryView.origin.host && url.port == DirectoryView.origin.port {
                decisionHandler(.allow); return
            }
            if url.host == "wa.me", action.targetFrame?.isMainFrame == true { UIApplication.shared.open(url) }
            decisionHandler(.cancel)
        }
    }
}
