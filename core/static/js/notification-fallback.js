/**
 * Notification Fallback System
 * This provides a fallback notification system when Firebase is unavailable
 */
const NotificationFallback = {
    // Track notifications
    notifications: [],

    // Initialize the fallback system
    init() {
        console.log('Initializing notification fallback system');

        // Listen for the custom app-notification events
        document.addEventListener('app-notification', (event) => {
            if (event.detail && event.detail.title) {
                this.showNotification(
                    event.detail.title,
                    event.detail.body || '',
                    event.detail.icon || '/static/images/logo.png'
                );
            }
        });

        // Create notification container
        this.createContainer();
    },

    // Create container for notifications
    createContainer() {
        if (!document.getElementById('notification-container')) {
            const container = document.createElement('div');
            container.id = 'notification-container';
            container.className = 'position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1050';
            container.style.maxWidth = '300px';
            document.body.appendChild(container);
        }
    },

    // Show a notification
    showNotification(title, body, icon) {
        // Save to history
        this.saveNotification({title, body, icon});

        // Try native notifications first
        if ('Notification' in window && Notification.permission === 'granted') {
            try {
                new Notification(title, {body, icon});
                return; // Success!
            } catch (e) {
                console.warn('Native notification failed, using fallback', e);
            }
        }

        // Fallback to the on-page notification
        this.showOnPageNotification(title, body, icon);
    },

    // Show on-page notification
    showOnPageNotification(title, body, icon) {
        const container = document.getElementById('notification-container');
        if (!container) return;

        const notification = document.createElement('div');
        notification.className = 'toast show';
        notification.setAttribute('role', 'alert');
        notification.setAttribute('aria-live', 'assertive');
        notification.setAttribute('aria-atomic', 'true');

        notification.innerHTML = `
            <div class="toast-header">
                ${icon ? `<img src="${icon}" class="rounded me-2" width="20" height="20" alt="Icon">` : ''}
                <strong class="me-auto">${title}</strong>
                <small class="text-muted">just now</small>
                <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body">${body}</div>
        `;

        container.appendChild(notification);

        // Remove after 5 seconds
        setTimeout(() => {
            notification.classList.remove('show');
            setTimeout(() => notification.remove(), 150);
        }, 5000);
    },

    // Save notification to history for potential later viewing
    saveNotification(notification) {
        try {
            this.notifications.push({
                id: Date.now(),
                title: notification.title,
                body: notification.body,
                icon: notification.icon,
                timestamp: new Date().toISOString()
            });

            // Keep only last 20 notifications
            if (this.notifications.length > 20) {
                this.notifications = this.notifications.slice(-20);
            }

            // Optionally save to localStorage
            if (window.localStorage) {
                localStorage.setItem('notifications', JSON.stringify(this.notifications));
            }
        } catch (e) {
            console.error('Failed to save notification', e);
        }
    }
};

// Initialize the fallback system
document.addEventListener('DOMContentLoaded', () => {
    NotificationFallback.init();
});
