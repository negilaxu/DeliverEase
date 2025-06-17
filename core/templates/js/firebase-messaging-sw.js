// Service worker imports
importScripts("https://www.gstatic.com/firebasejs/11.0.2/firebase-app-compat.js");
importScripts("https://www.gstatic.com/firebasejs/11.0.2/firebase-messaging-compat.js");

// Cache name and files to cache
const CACHE_NAME = "deliverease-firebase-cache-v1";

try {
    // Initialize Firebase using template variables
    const firebaseConfig = {
        apiKey: "{{ FIREBASE_API_KEY }}",
        authDomain: "{{ FIREBASE_AUTH_DOMAIN }}",
        projectId: "{{ FIREBASE_PROJECT_ID }}",
        storageBucket: "{{ FIREBASE_STORAGE_BUCKET }}",
        messagingSenderId: "{{ FIREBASE_MESSAGING_SENDER_ID }}",
        appId: "{{ FIREBASE_APP_ID }}",
        databaseURL: "{{ FIREBASE_DATABASE_URL }}"
    };

    // Only add databaseURL if it exists and is not empty
    {% if FIREBASE_DATABASE_URL %}
    firebaseConfig.databaseURL = "{{ FIREBASE_DATABASE_URL }}";
    {% endif %}

    // Initialize Firebase
    firebase.initializeApp(firebaseConfig);

    // Get messaging instance
    const messaging = firebase.messaging();

    // Handle background notifications
    messaging.onBackgroundMessage((payload) => {
        console.log('[firebase-messaging-sw.js] Received background message ', payload);

        const notificationTitle = payload.notification.title || 'New Notification';
        const notificationOptions = {
            body: payload.notification.body || 'New delivery job available',
            icon: '/static/images/logo.png',
            badge: '/static/images/badge.png',
            data: payload.data,
            actions: [
                {
                    action: 'view_job',
                    title: 'View Job'
                }
            ],
            vibrate: [200, 100, 200],
            tag: 'delivery-notification'
        };

        return self.registration.showNotification(notificationTitle, notificationOptions);
    });

    // Handle notification click
    self.addEventListener('notificationclick', function(event) {
        console.log('Notification click received:', event);

        event.notification.close();

        if (event.action === 'view_job') {
            // Handle the view job action
            const jobId = event.notification.data?.jobId;
            if (jobId) {
                event.waitUntil(
                    clients.openWindow(`/customer/jobs/${jobId}/`)
                );
            }
        }
    });

} catch (error) {
    console.error('Error initializing Firebase in service worker:', error);
}
