/**
 * Retry Service for handling failed network requests
 */
(function() {
    // Don't reinitialize if already exists
    if (window.RetryService) {
        console.log('RetryService already exists, skipping initialization');
        return;
    }

    const RetryService = {
        // Default retry configuration
        defaultConfig: {
            maxAttempts: 3,
            initialDelay: 1000,
            maxDelay: 10000,
            backoffFactor: 2
        },

        // Fetch with retry
        async fetchWithRetry(url, options = {}) {
            const config = {
                ...this.defaultConfig,
                ...(options.retry || {})
            };

            let attempt = 0;
            let delay = config.initialDelay;

            while (attempt < config.maxAttempts) {
                try {
                    const response = await fetch(url, options);

                    // If response is ok, return it
                    if (response.ok) {
                        return response;
                    }

                    // If we get a 404 or 403, don't retry
                    if (response.status === 404 || response.status === 403) {
                        return response;
                    }

                    // Otherwise, throw to trigger retry
                    throw new Error(`HTTP error! status: ${response.status}`);
                } catch (error) {
                    attempt++;

                    // If this was the last attempt, throw the error
                    if (attempt >= config.maxAttempts) {
                        throw error;
                    }

                    // Log retry attempt
                    console.log(`Retry attempt ${attempt} for ${url}`);

                    // Call onRetry callback if provided
                    if (config.onRetry) {
                        config.onRetry({ attempt, error, delay });
                    }

                    // Wait before retrying
                    await new Promise(resolve => setTimeout(resolve, delay));

                    // Increase delay for next attempt
                    delay = Math.min(delay * config.backoffFactor, config.maxDelay);
                }
            }
        }
    };

    // Expose to window
    window.RetryService = RetryService;
})();
