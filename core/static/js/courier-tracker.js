(function () {
    let map, courierMarker, directionsRenderer, infoWindow, pollingInterval;
    let userInteracted = false;
    const POLLING_INTERVAL_MS = 5000;

    function initMap() {
        if (typeof google === 'undefined' || !google.maps) {
            showError('Failed to load map');
            return;
        }

        map = new google.maps.Map(document.getElementById("map"), {
            center: { lat: jobData.pickupLat, lng: jobData.pickupLng },
            zoom: 13,
            mapTypeControl: false,
            fullscreenControl: true
        });

        map.addListener('dragstart', () => { userInteracted = true; });
        map.addListener('zoom_changed', () => { userInteracted = true; });

        directionsRenderer = new google.maps.DirectionsRenderer({
            suppressMarkers: true,
            polylineOptions: { strokeColor: '#4285F4', strokeWeight: 5, strokeOpacity: 0.7 }
        });
        directionsRenderer.setMap(map);

        const directionsService = new google.maps.DirectionsService();
        directionsService.route({
            origin: { lat: jobData.pickupLat, lng: jobData.pickupLng },
            destination: { lat: jobData.deliveryLat, lng: jobData.deliveryLng },
            travelMode: google.maps.TravelMode.DRIVING
        }, (response, status) => {
            if (status === 'OK') {
                directionsRenderer.setDirections(response);
                new google.maps.Marker({
                    position: { lat: jobData.pickupLat, lng: jobData.pickupLng },
                    map,
                    title: "Pickup Location",
                    icon: { url: jobData.staticImages.start, scaledSize: new google.maps.Size(32, 32) }
                });
                new google.maps.Marker({
                    position: { lat: jobData.deliveryLat, lng: jobData.deliveryLng },
                    map,
                    title: "Delivery Location",
                    icon: { url: jobData.staticImages.end, scaledSize: new google.maps.Size(32, 32) }
                });
            } else {
                showError('Unable to calculate route');
            }
        });

        infoWindow = new google.maps.InfoWindow();
        fetchCourierLocation();
        pollingInterval = setInterval(fetchCourierLocation, POLLING_INTERVAL_MS);
    }

    function fetchCourierLocation() {
        const statusElement = document.getElementById('status-message');
        const trackingStatusElement = document.querySelector('.tracking-status');

        if (!jobData || !jobData.id) {
            showError('Missing job data');
            return;
        }

        fetch(`/api/job/courier_location/${jobId}/`, {
            method: 'GET',
            headers: {
                'Content-Type': 'application/json',
                'X-Requested-With': 'XMLHttpRequest'
            },
            // Add cache control to prevent caching of location data
            cache: 'no-store'
        })
        .then(response => {
            if (!response.ok) {
                throw new Error(`Server responded with ${response.status}`);
            }
            return response.json();
        })
        .then(data => {
            if (data.success && data.latitude && data.longitude) {
                // Show status based on job status
                if (data.status === 'DEL') {
                    showStatus('Job completed');
                }

                if (trackingStatusElement) {
                    trackingStatusElement.innerHTML = `
                        <span class="badge bg-success mb-2">Online</span>
                        <span class="ms-2">Courier last seen: ${new Date(data.last_updated).toLocaleTimeString()}</span>
                    `;
                }

                updateCourierMarker(data.latitude, data.longitude, data.last_updated);
            } else {
                const message = data.message || 'No location data available';
                showStatus(message);

                if (infoWindow && map) {
                    infoWindow.setContent(`<div style="padding:10px;">${message}</div>`);
                    infoWindow.open(map);
                }
            }
        })
        .catch(error => {
            console.error('Error tracking courier:', error);
            showError('Error tracking courier location. Retrying...');
            // Don't cancel polling on error
        });
    }

    function updateCourierMarker(lat, lng, lastUpdated) {
        const position = { lat, lng };
        if (!courierMarker) {
            courierMarker = new google.maps.Marker({
                position,
                map,
                title: "Courier",
                icon: { url: jobData.staticImages.courier, scaledSize: new google.maps.Size(40, 40) },
                animation: google.maps.Animation.DROP
            });
            courierMarker.addListener('click', () => {
                infoWindow.setContent(`<div style="padding:10px;">Courier<br>Last updated: ${new Date(lastUpdated).toLocaleTimeString()}</div>`);
                infoWindow.open(map, courierMarker);
            });
        } else {
            courierMarker.setPosition(position);
        }
        if (!userInteracted) map.panTo(position);
    }

    function showStatus(message) {
        const statusMsg = document.getElementById('status-message');
        if (statusMsg) {
            statusMsg.classList.remove('d-none');
            statusMsg.innerHTML = `<i class="fas fa-info-circle"></i> ${message}`;
        }
    }

    function showError(message) {
        const statusMsg = document.getElementById('status-message');
        if (statusMsg) {
            statusMsg.classList.remove('d-none');
            statusMsg.classList.add('bg-danger', 'text-white');
            statusMsg.innerHTML = `<i class="fas fa-exclamation-triangle"></i> ${message}`;
        }
    }

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    window.addEventListener('beforeunload', () => clearInterval(pollingInterval));
    window.initMap = initMap;
})();
