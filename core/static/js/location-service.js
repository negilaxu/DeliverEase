/**
 * Battery-efficient location tracking service
 */
(function() {
    // Don't reinitialize if already exists
    if (window.LocationService) {
        console.log('LocationService already exists, skipping initialization');
        return;
    }

    const LocationService = {
        watchId: null,
        isActive: false,
        lastPosition: null,
        listeners: [],
        updateIntervals: {
            ACTIVE: 15000,     // 15 seconds when actively using
            IDLE: 60000,       // 1 minute when idle
            BACKGROUND: 300000 // 5 minutes in background
        },
        currentInterval: null,
        firebaseAvailable: false,
        permissionGranted: false,

        async requestLocationPermission() {
            console.log('Requesting location permission...');

            if (this.permissionGranted) {
                console.log('Permission already granted');
                return true;
            }

            if (!navigator.geolocation) {
                console.error('Geolocation not supported');
                throw new Error('Geolocation not supported');
            }

            try {
                // First check if permission is already granted
                const permissionStatus = await navigator.permissions.query({ name: 'geolocation' });
                console.log('Current permission status:', permissionStatus.state);

                if (permissionStatus.state === 'granted') {
                    console.log('Permission already granted by browser');
                    this.permissionGranted = true;
                    return true;
                }

                if (permissionStatus.state === 'denied') {
                    console.log('Permission denied by browser');
                    throw new Error('Location permission denied by browser settings');
                }

                // If we get here, permission state is 'prompt'
                console.log('Permission state is prompt, requesting permission...');

                // Instead of showing our own dialog, let the browser handle it
                return new Promise((resolve, reject) => {
                    navigator.geolocation.getCurrentPosition(
                        (position) => {
                            console.log('Location permission granted');
                            this.permissionGranted = true;
                            resolve(true);
                        },
                        (error) => {
                            console.error('Location permission error:', error);
                            this.permissionGranted = false;
                            reject(new Error('Location permission denied by user'));
                        },
                        {
                            enableHighAccuracy: true,
                            timeout: 10000,
                            maximumAge: 0
                        }
                    );
                });
            } catch (error) {
                console.error('Error in requestLocationPermission:', error);
                this.permissionGranted = false;
                throw error;
            }
        },

        checkFirebase() {
            try {
                this.firebaseAvailable = typeof firebase !== 'undefined' &&
                    firebase !== null &&
                    typeof firebase.database === 'function';

                if (!this.firebaseAvailable) {
                    console.warn('Firebase not available - will use fallback location tracking');
                }
            } catch (e) {
                console.error('Error checking Firebase availability:', e);
                this.firebaseAvailable = false;
            }
        },

        // Initialize the service
        init() {
            console.log('LocationService initialized');
            this.currentInterval = this.updateIntervals.ACTIVE;

            // Listen for visibility changes to adjust tracking frequency
            document.addEventListener('visibilitychange', () => {
                this.handleVisibilityChange();
            });

            // Handle online/offline status
            window.addEventListener('online', () => this.handleOnlineStatus(true));
            window.addEventListener('offline', () => this.handleOnlineStatus(false));
        },

        // Handle visibility change
        handleVisibilityChange() {
            if (document.visibilityState === 'visible') {
                console.log('App visible - using active tracking interval');
                this.currentInterval = this.updateIntervals.ACTIVE;
            } else {
                console.log('App in background - using background tracking interval');
                this.currentInterval = this.updateIntervals.BACKGROUND;
            }

            // Restart tracking with new interval if active
            if (this.isActive) {
                this.stopTracking();
                this.startTracking();
            }
        },

        // Handle online/offline status changes
        handleOnlineStatus(isOnline) {
            console.log('Network status change:', isOnline ? 'online' : 'offline');
            if (!isOnline && this.isActive) {
                console.log('Offline mode: Location updates will be queued');
            }
        },

        // Start tracking
        startTracking() {
            if (this.isActive) {
                console.log('Location tracking already active');
                return;
            }

            // First check if geolocation is supported
            if (!navigator.geolocation) {
                const error = new Error('Geolocation not supported by this browser');
                console.error(error);
                this.notifyListeners(null, error);
                alert('Your browser does not support location tracking. Please use a modern browser.');
                return;
            }

            // Check current permission state
            navigator.permissions.query({ name: 'geolocation' })
                .then(permissionStatus => {
                    console.log('Current permission status:', permissionStatus.state);

                    if (permissionStatus.state === 'denied') {
                        throw new Error('Location permission denied. Please enable location access in your browser settings.');
                    }

                    // If permission is prompt or granted, proceed with tracking
                    return this.requestLocationPermission();
                })
                .then(() => {
                    this.isActive = true;
                    console.log('Starting location tracking with interval:', this.currentInterval/1000, 'seconds');

                    // Get initial position with retry mechanism
                    const getPosition = (retryCount = 0) => {
                        navigator.geolocation.getCurrentPosition(
                            (position) => {
                                const initialPosition = {
                                    latitude: position.coords.latitude,
                                    longitude: position.coords.longitude,
                                    accuracy: position.coords.accuracy,
                                    timestamp: position.timestamp
                                };

                                this.lastPosition = initialPosition;
                                this.sendPositionToServer(initialPosition);
                                this.notifyListeners(initialPosition);

                                // Set up interval for regular updates
                                this.intervalId = setInterval(() => {
                                    this.updatePosition();
                                }, this.currentInterval);
                            },
                            (error) => {
                                console.error('Error getting initial position:', error);

                                // Retry up to 3 times with increasing timeouts
                                if (retryCount < 3) {
                                    console.log(`Retrying position request (${retryCount + 1}/3)...`);
                                    setTimeout(() => {
                                        getPosition(retryCount + 1);
                                    }, (retryCount + 1) * 2000); // 2s, 4s, 6s delays
                                } else {
                                    this.notifyListeners(null, error);
                                    let errorMessage = "Unable to get your location. Please check your GPS settings.";
                                    if (error.code === error.PERMISSION_DENIED) {
                                        errorMessage = "Location access denied. Please enable location permissions in your browser settings.";
                                    } else if (error.code === error.POSITION_UNAVAILABLE) {
                                        errorMessage = "Location information is unavailable. Please check your GPS settings.";
                                    } else if (error.code === error.TIMEOUT) {
                                        errorMessage = "Location request timed out. Please check your GPS settings.";
                                    }
                                    alert(errorMessage);
                                }
                            },
                            {
                                enableHighAccuracy: true,
                                timeout: 10000,
                                maximumAge: 0
                            }
                        );
                    };

                    // Start position acquisition
                    getPosition();
                })
                .catch(error => {
                    console.error('Failed to start location tracking:', error);
                    this.notifyListeners(null, error);

                    // Show appropriate error message
                    let errorMessage = "Location access denied! Some features may not work properly.";
                    if (error.message.includes('timed out')) {
                        errorMessage = "Location request timed out. Please check your GPS settings.";
                    } else if (error.message.includes('not supported')) {
                        errorMessage = "Geolocation is not supported by your browser.";
                    } else if (error.message.includes('denied')) {
                        errorMessage = "Location access denied. Please enable location permissions in your browser settings.";
                    }
                    alert(errorMessage);
                });
        },

        // Stop tracking
        stopTracking() {
            if (!this.isActive) return;

            this.isActive = false;
            console.log('Stopping location tracking');

            if (this.intervalId) {
                clearInterval(this.intervalId);
                this.intervalId = null;
            }
        },

        // Update position
        updatePosition() {
            if (!navigator.geolocation) {
                console.error('Geolocation not supported by this browser');
                this.notifyListeners(null, 'Geolocation not supported by this browser');
                return;
            }

            navigator.geolocation.getCurrentPosition(
                (position) => {
                    const newPosition = {
                        latitude: position.coords.latitude,
                        longitude: position.coords.longitude,
                        accuracy: position.coords.accuracy,
                        timestamp: position.timestamp
                    };

                    // Check if the movement is significant enough to report
                    const isSignificant = !this.lastPosition ||
                        this.isSignificantMovement(newPosition);

                    if (isSignificant) {
                        this.lastPosition = newPosition;
                        this.sendPositionToServer(newPosition);
                        this.notifyListeners(newPosition);
                    }
                },
                (error) => {
                    let errorMessage;
                    switch(error.code) {
                        case error.PERMISSION_DENIED:
                            errorMessage = "Location access denied! Please enable location permissions.";
                            break;
                        case error.POSITION_UNAVAILABLE:
                            errorMessage = "Location information is unavailable.";
                            break;
                        case error.TIMEOUT:
                            errorMessage = "Location request timed out.";
                            break;
                        default:
                            errorMessage = "An unknown error occurred accessing your location.";
                    }
                    console.error('Geolocation error:', errorMessage);
                    this.notifyListeners(null, errorMessage);
                },
                {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 60000
                }
            );
        },

        // Determine if movement is significant (to avoid tiny updates)
        isSignificantMovement(newPosition) {
            if (!this.lastPosition) return true;

            // Calculate distance between points - simplified version
            const distance = this.calculateDistance(
                this.lastPosition.latitude, this.lastPosition.longitude,
                newPosition.latitude, newPosition.longitude
            );

            // Consider significant if moved more than 10 meters
            return distance > 10;
        },

        // Calculate distance between coordinates in meters
        calculateDistance(lat1, lon1, lat2, lon2) {
            const R = 6371e3; // Earth radius in meters
            const φ1 = lat1 * Math.PI/180;
            const φ2 = lat2 * Math.PI/180;
            const Δφ = (lat2-lat1) * Math.PI/180;
            const Δλ = (lon2-lon1) * Math.PI/180;

            const a = Math.sin(Δφ/2) * Math.sin(Δφ/2) +
                    Math.cos(φ1) * Math.cos(φ2) *
                    Math.sin(Δλ/2) * Math.sin(Δλ/2);
            const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
            return R * c;
        },

        // Send position to server
        sendPositionToServer(position) {
            if (!position) return;

            // Get job ID (you need to make this available somehow)
            const jobId = window.currentJobId || document.querySelector('meta[name="job-id"]')?.content;
            if (!jobId) {
                console.warn('No job ID found, skipping Firebase update');
                return;
            }

            // Send to Firebase
            if (this.firebaseAvailable && jobId) {
                try {
                    firebase.database().ref(`courier_locations/${jobId}`).set({
                        lat: position.latitude,
                        lng: position.longitude,
                        accuracy: position.accuracy,
                        timestamp: firebase.database.ServerValue.TIMESTAMP
                    });
                    console.log('Location updated in Firebase');
                } catch (error) {
                    console.error('Firebase update failed:', error);
                }
            } else if (jobId) {
                console.log('Firebase unavailable, skipping real-time location update');
            }

            // Check if we're online
            if (!navigator.onLine) {
                console.log('Offline: Queuing location update');
                if (window.OfflineManager) {
                    window.OfflineManager.storeLocationUpdate(position);
                }
                return;
            }

            // Get courier ID from window object OR meta tag
            const courierId = window.courierId || document.querySelector('meta[name="courier-id"]')?.content;
            if (!courierId) {
                console.error('No courier ID found, skipping server update');
                return;
            }

            const csrfToken = this.getCsrfToken();
            if (!csrfToken) {
                console.error('CSRF token not found');
                return;
            }

            fetch('/api/update_courier_location/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({
                    courier_id: courierId,
                    latitude: position.latitude,
                    longitude: position.longitude
                })
            })
            .then(response => {
                if (!response.ok) throw new Error(`Server responded with ${response.status}`);
                return response.json();
            })
            .then(data => {
                console.log('Location update success:', data);
            })
            .catch(error => {
                console.error('Location update failed:', error);
                // Store for later if offline manager is available
                if (window.OfflineManager) {
                    window.OfflineManager.storeLocationUpdate(position);
                }
            });
        },

        // Get CSRF token from cookie
        getCsrfToken() {
            return document.cookie.split('; ')
                .find(row => row.startsWith('csrftoken='))
                ?.split('=')[1] || '';
        },

        // Add a position listener
        addListener(callback) {
            if (typeof callback === 'function' && !this.listeners.includes(callback)) {
                this.listeners.push(callback);

                // If we have a last position, notify immediately
                if (this.lastPosition) {
                    callback(this.lastPosition);
                }
            }
        },

        // Remove a position listener
        removeListener(callback) {
            const index = this.listeners.indexOf(callback);
            if (index !== -1) {
                this.listeners.splice(index, 1);
            }
        },

        // Notify all listeners
        notifyListeners(position) {
            this.listeners.forEach(listener => {
                try {
                    listener(position);
                } catch (e) {
                    console.error('Error in location listener:', e);
                }
            });
        }
    };

    // Make it globally available
    window.LocationService = LocationService;
})();
