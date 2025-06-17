/**
 * Offline Manager for handling offline operations
 */
(function() {
    // Don't reinitialize if already exists
    if (window.OfflineManager) {
        console.log('OfflineManager already exists, skipping initialization');
        return;
    }

    const OfflineManager = {
        // Store name for IndexedDB
        storeName: 'offlineQueue',
        dbName: 'delivereaseOfflineDB',
        version: 1,

        // Initialize the offline manager
        async init() {
            try {
                // Open IndexedDB
                const request = indexedDB.open(this.dbName, this.version);

                request.onerror = (event) => {
                    console.error('Error opening IndexedDB:', event.target.error);
                };

                request.onupgradeneeded = (event) => {
                    const db = event.target.result;
                    if (!db.objectStoreNames.contains(this.storeName)) {
                        db.createObjectStore(this.storeName, { keyPath: 'id', autoIncrement: true });
                    }
                };

                // Wait for DB to be ready
                await new Promise((resolve, reject) => {
                    request.onsuccess = () => resolve(request.result);
                    request.onerror = () => reject(request.error);
                });

                console.log('OfflineManager initialized successfully');
            } catch (error) {
                console.error('Failed to initialize OfflineManager:', error);
            }
        },

        // Store a location update for later
        async storeLocationUpdate(locationData) {
            try {
                const db = await this.getDB();
                const transaction = db.transaction([this.storeName], 'readwrite');
                const store = transaction.objectStore(this.storeName);

                // Add timestamp
                const item = {
                    ...locationData,
                    timestamp: Date.now()
                };

                await store.add(item);
                console.log('Location update stored for offline use');
            } catch (error) {
                console.error('Failed to store location update:', error);
            }
        },

        // Process stored updates when back online
        async processStoredUpdates() {
            try {
                const db = await this.getDB();
                const transaction = db.transaction([this.storeName], 'readwrite');
                const store = transaction.objectStore(this.storeName);
                const items = await store.getAll();

                for (const item of items) {
                    try {
                        await this.processLocationItem(item, store);
                    } catch (error) {
                        console.error('Failed to process stored update:', error);
                    }
                }
            } catch (error) {
                console.error('Failed to process stored updates:', error);
            }
        },

        // Process a single location update
        async processLocationItem(item, store) {
            try {
                const response = await fetch('/api/update_courier_location/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({
                        courier_id: item.courier_id,
                        latitude: item.latitude,
                        longitude: item.longitude,
                        timestamp: item.timestamp
                    })
                });

                if (response.ok) {
                    // Remove from queue on success
                    await store.delete(item.id);
                    console.log('Stored location update processed successfully');
                    return true;
                }

                throw new Error('Location update failed');
            } catch (error) {
                console.error('Failed to process location update:', error);
                // Only keep recent location updates (last 30 minutes)
                if (Date.now() - item.timestamp > 1800000) {
                    await store.delete(item.id);
                }
                return false;
            }
        },

        // Get CSRF token from cookie
        getCsrfToken() {
            return document.cookie.split('; ')
                .find(row => row.startsWith('csrftoken='))
                ?.split('=')[1] || '';
        },

        // Get IndexedDB instance
        async getDB() {
            return new Promise((resolve, reject) => {
                const request = indexedDB.open(this.dbName, this.version);
                request.onsuccess = () => resolve(request.result);
                request.onerror = () => reject(request.error);
            });
        }
    };

    // Initialize when the page loads
    document.addEventListener('DOMContentLoaded', () => {
        OfflineManager.init();
    });

    // Process stored updates when back online
    window.addEventListener('online', () => {
        OfflineManager.processStoredUpdates();
    });

    // Expose to window
    window.OfflineManager = OfflineManager;
})();
