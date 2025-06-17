// Cache names with versioning
const STATIC_CACHE = 'deliverease-static-v2';
const DYNAMIC_CACHE = 'deliverease-dynamic-v2';
const OFFLINE_PAGE = '/offline/';

// Assets to cache on installation
const STATIC_ASSETS = [
    '/',
    OFFLINE_PAGE,
    '/static/css/bootstrap.min.css',
    '/static/js/bootstrap.bundle.min.js',
    '/static/js/app-install.js',
    '/static/images/icons/icon-192x192.png',
    '/static/images/icons/icon-512x512.png'
];

    // Install event - Cache core assets with error handling
    self.addEventListener('install', event => {
    console.log('[Service Worker] Installing...');

    event.waitUntil(
        caches.open(STATIC_CACHE)
        .then(cache => {
            console.log('[Service Worker] Caching app shell');
            return cache.addAll(STATIC_ASSETS).catch(error => {
            console.error('[Service Worker] Caching failed:', error);
            // Continue installation even if some assets fail to cache
            return Promise.resolve();
            });
        })
        .then(() => {
            console.log('[Service Worker] Skip waiting');
            return self.skipWaiting();
        })
    );
    });

    // Activate event - Clean up old caches
    self.addEventListener('activate', event => {
    console.log('[Service Worker] Activating...');

    event.waitUntil(
        caches.keys()
        .then(keyList => {
            return Promise.all(keyList.map(key => {
            if (key !== STATIC_CACHE && key !== DYNAMIC_CACHE && key.startsWith('deliverease-')) {
                console.log('[Service Worker] Removing old cache:', key);
                return caches.delete(key);
            }
            }));
        })
        .then(() => self.clients.claim())
    );
    });

    // Fetch event - Enhanced caching strategy
    self.addEventListener('fetch', event => {
    // Skip non-GET requests and Firebase-related requests
    if (event.request.method !== 'GET' ||
        event.request.url.includes('firebase') ||
        event.request.url.includes('messaging') ||
        !event.request.url.startsWith('http')) {
        return;
    }

    // For HTML pages (navigation requests)
    if (event.request.mode === 'navigate') {
        event.respondWith(
        fetch(event.request)
            .then(response => {
            // If successful, clone and cache
            if (response.ok) {
                const clonedResponse = response.clone();
                caches.open(DYNAMIC_CACHE).then(cache => {
                cache.put(event.request, clonedResponse);
                });
            }
            return response;
            })
            .catch(() => {
            // If offline, try to serve from cache first
            return caches.match(event.request)
                .then(cachedResponse => {
                return cachedResponse || caches.match(OFFLINE_PAGE);
                });
            })
        );
        return;
    }

    // For other assets - Cache First then Network
    if (event.request.url.includes('/static/')) {
        event.respondWith(
        caches.match(event.request)
            .then(cachedResponse => {
            // Return cached response if available
            if (cachedResponse) {
                return cachedResponse;
            }

            // Otherwise fetch from network
            return fetch(event.request)
                .then(response => {
                // Clone and cache valid responses
                if (response.ok) {
                    const responseToCache = response.clone();
                    caches.open(DYNAMIC_CACHE)
                    .then(cache => {
                        cache.put(event.request, responseToCache);
                    });
                }
                return response;
                })
                .catch(error => {
                console.error('[Service Worker] Fetch failed:', error);
                // Return appropriate fallback for image requests
                if (event.request.url.match(/\.(jpg|jpeg|png|gif|svg)$/)) {
                    return caches.match('/static/images/fallback-image.png');
                }
                return new Response('Resource not available offline');
                });
            })
        );
        return;
    }

    // For API requests - Network First with timeout
    event.respondWith(
        Promise.race([
        // Timeout after 3 seconds
        new Promise((_, reject) => {
            setTimeout(() => reject(new Error('timeout')), 3000);
        }),
        fetch(event.request)
        ])
        .then(response => {
        // Cache successful responses for API calls
        const clonedResponse = response.clone();
        caches.open(DYNAMIC_CACHE).then(cache => {
            cache.put(event.request, clonedResponse);
        });
        return response;
        })
        .catch(() => {
        // Try from cache if network fails
        return caches.match(event.request);
        })
    );
    });

    // Handle push notifications
    self.addEventListener('push', event => {
    if (!event.data) return;

    try {
        const data = event.data.json();
        const options = {
        body: data.body || 'New notification',
        icon: '/static/images/icons/icon-192x192.png',
        badge: '/static/images/icons/badge-96x96.png',
        vibrate: [100, 50, 100],
        data: {
            url: data.url || '/'
        }
        };

        event.waitUntil(
        self.registration.showNotification(data.title || 'DeliverEase', options)
        );
    } catch (error) {
        console.error('[Service Worker] Push notification error:', error);
    }
    });

    // Open the page when notification is clicked
    self.addEventListener('notificationclick', event => {
    event.notification.close();

    if (event.notification.data && event.notification.data.url) {
        event.waitUntil(
        clients.openWindow(event.notification.data.url)
        );
    }
    });
