package co.emprendeu.mobile;

// Clases del SDK: actividad, diálogos, selección de documentos y navegación web.
// Estas importaciones usan Android; no descargan dependencias durante la ejecución.
import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.content.Intent;
import android.content.ActivityNotFoundException;
import android.net.Uri;
import android.webkit.*;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.View;
import android.widget.FrameLayout;
import android.graphics.Color;
import android.widget.Toast;
import android.annotation.SuppressLint;
import java.net.URI;

public final class MainActivity extends Activity {
    // El WebView dibuja la interfaz remota y picker conserva la respuesta pendiente del selector.
    private WebView web;
    private ValueCallback<Uri[]> picker;
    private final URI origin = URI.create(BuildConfig.ORIGIN); // Gradle incorpora este origen al APK.

    private boolean isApp(Uri url) {
        // Se compara el origen completo, no un prefijo de texto que podría coincidir con otro dominio.
        return origin.getScheme().equals(url.getScheme()) && origin.getHost().equalsIgnoreCase(url.getHost())
            && origin.getPort()==url.getPort() && url.getUserInfo()==null;
    }

    @SuppressLint("SetJavaScriptEnabled")
    // La interfaz compartida necesita JavaScript para vistas, formularios y llamadas a la API.
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        // Solo debug permite inspeccionar el WebView con DevTools y las pruebas automatizadas.
        WebView.setWebContentsDebuggingEnabled(BuildConfig.DEBUG);
        // Se ajusta el contenedor nativo, no el desplazamiento interno del WebView.
        // Así la navegación CSS fija queda por encima de las barras del sistema.
        FrameLayout container = new FrameLayout(this);
        container.setBackgroundColor(Color.WHITE);
        container.addView(web, new FrameLayout.LayoutParams(
            FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT));
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            // Insets incluye barras, recortes de pantalla y teclado virtual.
            getWindow().setDecorFitsSystemWindows(false);
            container.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets safe=insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(safe.left,safe.top,safe.right,safe.bottom);
                return WindowInsets.CONSUMED;
            });
        } else {
            // Compatibilidad con Android anterior a WindowInsetsController.
            getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR);
        }
        getWindow().setStatusBarColor(Color.WHITE);
        getWindow().setNavigationBarColor(Color.WHITE);
        setContentView(container);
        if (android.os.Build.VERSION.SDK_INT >= 30) {
            getWindow().getInsetsController().setSystemBarsAppearance(
                WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS,
                WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS);
        }
        container.requestApplyInsets();
        // El contenido remoto no necesita leer rutas locales ni recursos content:// directamente.
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web,false);
        // WebViewClient controla navegación y errores de carga de documentos.
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request){
                Uri url=request.getUrl();
                if (isApp(url)) return false;
                // false mantiene navegación interna; true indica que la actividad la interceptó.
                if(request.isForMainFrame() && "https".equals(url.getScheme()) && "wa.me".equals(url.getHost())){
                    try { startActivity(new Intent(Intent.ACTION_VIEW,url)); }
                    // El sistema elige WhatsApp o el navegador disponible para el enlace HTTPS.
                    catch(ActivityNotFoundException e){ Toast.makeText(MainActivity.this,"Instala un navegador para abrir WhatsApp.",Toast.LENGTH_LONG).show(); }
                }
                return true;
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError error){
                // Un fallo de una imagen secundaria no debe abrir un diálogo que bloquee toda la app.
                if(req.isForMainFrame() && !isFinishing())
                    new AlertDialog.Builder(MainActivity.this).setTitle("No hay conexión con el directorio")
                        .setMessage("Comprueba tu conexión e inténtalo de nuevo.")
                        .setPositiveButton("Reintentar",(d,w)->web.loadUrl(BuildConfig.ORIGIN)).show();
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            // Conecta input type=file de HTML con el selector de documentos de Android.
            @Override public boolean onShowFileChooser(WebView view,ValueCallback<Uri[]> callback,FileChooserParams params){
                if(picker!=null) picker.onReceiveValue(null);
                // Cancela el selector anterior antes de guardar una nueva devolución de resultado.
                picker=callback;
                Intent choose=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*");
                // Código 42 identifica esta solicitud cuando vuelve onActivityResult.
                try{startActivityForResult(choose,42);}catch(ActivityNotFoundException e){picker.onReceiveValue(null);picker=null;}
                return true;
            }
        });
        // Tras recrear la actividad se intenta restaurar el historial antes de cargar la portada.
        if(state==null || web.restoreState(state)==null) web.loadUrl(BuildConfig.ORIGIN);
    }
    @Override protected void onActivityResult(int code,int result,Intent data){
        // Solo se aceptan documentos del proveedor del sistema, representados con content://.
        super.onActivityResult(code,result,data);
        if(code==42 && picker!=null){
            Uri uri=result==RESULT_OK && data!=null?data.getData():null;
            picker.onReceiveValue(uri!=null && "content".equals(uri.getScheme())?new Uri[]{uri}:null);
            picker=null;
        }
    }
    // Android puede recrear la actividad; se conserva el estado de navegación en su Bundle.
    @Override protected void onSaveInstanceState(Bundle state){super.onSaveInstanceState(state);web.saveState(state);}
    // Atrás primero recorre el historial web y solo después cierra la actividad.
    @Override public void onBackPressed(){if(web.canGoBack())web.goBack();else super.onBackPressed();}
}
