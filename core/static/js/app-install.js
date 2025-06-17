// PWA Install Prompt
let deferredPrompt;

window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredPrompt = e;
    document.getElementById('install-button').classList.remove('d-none');
});

document.addEventListener('DOMContentLoaded', () => {
    const installButton = document.getElementById('install-button');

    // Listen for the beforeinstallprompt event
    window.addEventListener('beforeinstallprompt', (e) => {
        // Prevent the mini-infobar from appearing on mobile
        e.preventDefault();

        // Stash the event so it can be triggered later
        deferredPrompt = e;

        // Make the install button visible
        if (installButton) {
            installButton.classList.remove('d-none');
        }
    });

    // Attach the install action when button is clicked
    if (installButton) {
        installButton.addEventListener('click', async () => {
            if (!deferredPrompt) {
                console.log('Install prompt not available');
                return;
            }

            // Show the install prompt
            deferredPrompt.prompt();

            // Wait for the user to respond to the prompt
            const { outcome } = await deferredPrompt.userChoice;
            console.log(`User response to the install prompt: ${outcome}`);

            // Hide button after prompt
            installButton.classList.add('d-none');

            // Clear the deferredPrompt so it can't be used again
            deferredPrompt = null;
        });
    }

    // Listen for successful installation
    window.addEventListener('appinstalled', (evt) => {
        console.log('DeliverEase has been installed');
        // Optionally show a success message to the user
        if (typeof toast === 'function') {
            toast("App successfully installed! You can now access DeliverEase from your home screen.", "success");
        }
    });
});
