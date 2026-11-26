import SwiftUI // Estructura declarativa de la aplicación y sus ventanas.
import WebKit // Motor de navegación y protocolos de WKWebView.

@main
// Punto de entrada: crea una ventana cuyo contenido es el directorio web.
struct EmprendeApp: App {
    var body: some Scene { WindowGroup { DirectoryView() } }
}

struct DirectoryView: UIViewRepresentable {
    // UIViewRepresentable adapta una vista UIKit a la jerarquía de SwiftUI.
    // Este origen debe corresponder al servidor HTTPS del despliegue.
    static let origin = URL(string: "https://emprendeu.example")!

    // El coordinador recibe callbacks de WebKit fuera del ciclo declarativo de SwiftUI.
    func makeCoordinator() -> Coordinator { Coordinator() }
    func makeUIView(context: Context) -> WKWebView {
        let web = WKWebView()
        web.navigationDelegate = context.coordinator
        // Conserva el gesto horizontal para recorrer el historial de navegación.
        web.allowsBackForwardNavigationGestures = true
        web.load(URLRequest(url: Self.origin))
        return web
    }
    // Las actualizaciones de SwiftUI no deben recargar la página y perder el estado web.
    func updateUIView(_ view: WKWebView, context: Context) {}

    final class Coordinator: NSObject, WKNavigationDelegate {
        private func showRetry(_ web: WKWebView, error: Error) {
            // Cancelar una navegación es normal; tampoco se apilan alertas ya presentadas.
            guard (error as NSError).code != NSURLErrorCancelled,
                  let root = web.window?.rootViewController, root.presentedViewController == nil else { return }
            let alert = UIAlertController(title: "No se pudo abrir el directorio",
                                          message: "Comprueba tu conexión e inténtalo de nuevo.", preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Reintentar", style: .default) { _ in
                // El reintento vuelve al origen cuando el documento no llegó a cargarse.
                web.load(URLRequest(url: DirectoryView.origin))
            })
            root.present(alert, animated: true)
        }
        func webView(_ web: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
            // Fallo anterior a la carga del documento, por ejemplo al establecer conexión.
            showRetry(web, error: error)
        }
        func webView(_ web: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
            // Fallo después de iniciar la navegación del documento.
            showRetry(web, error: error)
        }
        func webView(_ web: WKWebView, decidePolicyFor action: WKNavigationAction,
                      decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
            // Cada rama resuelve una sola vez si WebKit puede continuar con esta URL.
            guard let url = action.request.url, url.scheme == "https", url.user == nil else {
                decisionHandler(.cancel); return
            }
            if url.host == DirectoryView.origin.host && url.port == DirectoryView.origin.port {
                // Las páginas del servidor permanecen dentro del cliente.
                decisionHandler(.allow); return
            }
            // WhatsApp se abre mediante el sistema, no dentro del directorio.
            if url.host == "wa.me", action.targetFrame?.isMainFrame == true { UIApplication.shared.open(url) }
            decisionHandler(.cancel)
        }
    }
}
