/* Service worker de Firebase Cloud Messaging.
 *
 * Django lo sirve en /firebase-messaging-sw.js con la configuración pública de
 * la app Web. El backend envía los push con la cuenta de servicio (FCM_CREDENCIALES).
 */
importScripts('https://www.gstatic.com/firebasejs/8.10.1/firebase-app.js');
importScripts('https://www.gstatic.com/firebasejs/8.10.1/firebase-messaging.js');

const firebaseConfig = {{ firebase_config_json|safe }};

if (firebaseConfig.apiKey) {
    firebase.initializeApp(firebaseConfig);
    const messaging = firebase.messaging();

    messaging.onBackgroundMessage(function (payload) {
        const datos = payload.data || {};
        const etiqueta = datos.solicitudId ? 'solicitud-' + datos.solicitudId : 'cambell';
        const notificacion = payload.notification || {};
        self.registration.showNotification(
            notificacion.title || 'Cambell',
            {
                body: notificacion.body || 'Tienes una notificación nueva.',
                tag: etiqueta,
                data: datos
            }
        );
    });
}

self.addEventListener('notificationclick', function (event) {
    event.notification.close();
    const datos = event.notification.data || {};
    const destino = datos.solicitudId ? '/solicitudes/' + datos.solicitudId + '/mensajes' : '/notificaciones';

    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (ventanas) {
            for (let i = 0; i < ventanas.length; i++) {
                const ventana = ventanas[i];
                if ('focus' in ventana) {
                    ventana.navigate(destino);
                    return ventana.focus();
                }
            }
            return clients.openWindow(destino);
        })
    );
});
