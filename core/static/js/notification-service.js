/**
 * Unified Notification Service
 * Handles notifications using Firebase if available, falls back to local system if not
 */
const NotificationService = {
    isFirebaseAvailable: false,

    // Initialize the service
    init() {
        // Check if Firebase is available
        this.checkFirebaseAvailability();

        // Listen for status changes
        document.addEventListener('firebase-online', () => {
            this.isFirebaseAvailable = true;
            console.log('Firebase is now available for notifications');
        });

        document.addEventListener('firebase-offline', () => {
            this.isFirebaseAvailable = false;
            console.log('Firebase is unavailable for notifications');
        });
    },

    // Check if Firebase is initialized and messaging is available
    checkFirebaseAvailability() {
        if (typeof firebaseStatus !== 'undefined') {
            this.isFirebaseAvailable = firebaseStatus.initialized && firebaseStatus.messaging;
        } else {
            this.isFirebaseAvailable = false;
        }
        return this.isFirebaseAvailable;
    },

    // Send a notification - will use Firebase if available, otherwise falls back to local
    sendNotification(title, body, icon = null) {
        if (this.isFirebaseAvailable && window.navigator.onLine) {
            // Try to use Firebase for the notification
            console.log('Using Firebase for notification');
            // The actual sending happens server-side, but we can still show locally
            this.showLocalNotification(title, body, icon);
        } else {
            // Use fallback mechanism
            console.log('Using fallback for notification');
            this.showLocalNotification(title, body, icon);
        }
    },

    // Show a local notification
    showLocalNotification(title, body, icon = null) {
        // Dispatch event for the fallback system to handle
        const event = new CustomEvent('app-notification', {
            detail: {
                title: title,
                body: body,
                icon: icon || '/static/images/logo.png'
            }
        });
        document.dispatchEvent(event);
    },

    // Check if notifications are permitted
    areNotificationsEnabled() {
        return 'Notification' in window && Notification.permission === 'granted';
    },

    // Request notification permission
    requestPermission() {
        return new Promise((resolve, reject) => {
            if (!('Notification' in window)) {
                reject(new Error('Notifications not supported'));
                return;
            }

            Notification.requestPermission()
                .then(permission => {
                    if (permission === 'granted') {
                        resolve(true);
                    } else {
                        resolve(false);
                    }
                })
                .catch(reject);
        });
    },

    // Error handler - MOVED INSIDE the object
    handleFirebaseError(error) {
        console.error('Firebase error:', error);

        // Specific error handling based on error codes
        if (error.code === 'messaging/permission-blocked') {
            this.showPermissionBlockedNotice();
        } else if (error.code === 'messaging/token-invalid') {
            this.refreshToken();
        } else {
            // Use fallback for other errors
            this.useFallbackNotification = true;
            document.dispatchEvent(new CustomEvent('firebase-offline'));
        }
    },

    // Add the missing methods referenced in error handler
    showPermissionBlockedNotice() {
        const notice = document.createElement('div');
        notice.className = 'alert alert-warning alert-dismissible fade show';
        notice.innerHTML = `
            <strong>Notifications Blocked</strong>
            <p>Please enable notifications for this site in your browser settings.</p>
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        `;
        document.body.insertAdjacentElement('afterbegin', notice);
    },

    refreshToken() {
        // Get a new FCM token
        if (firebase && firebase.messaging) {
            firebase.messaging().getToken()
                .then(token => {
                    if (token) this.sendTokenToServer(token);
                })
                .catch(err => console.error('Failed to refresh token:', err));
        }
    }
};

// Initialize the service
document.addEventListener('DOMContentLoaded', () => {
    NotificationService.init();

    // Make it globally available
    window.NotificationService = NotificationService;
});
