/**
 * ReadVault Browser Extension - Background Service Worker
 *
 * Handles the communication between the popup, content script,
 * and the ReadVault server. Manages the server URL configuration
 * and processes bookmark save requests.
 */

// Default server URL (user can change this)
let serverUrl = localStorage.getItem('readvault_server_url') || 'http://localhost:5000';

/**
 * Save a bookmark to the ReadVault server.
 *
 * @param {Object} bookmarkData - Bookmark information.
 * @param {string} bookmarkData.url - Page URL.
 * @param {string} bookmarkData.title - Page title.
 * @returns {Promise<Object>} Server response.
 */
async function saveBookmark(bookmarkData) {
    try {
        const response = await fetch(`${serverUrl}/api/quick-add`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                url: bookmarkData.url,
                title: bookmarkData.title,
            }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || `Server error: ${response.status}`);
        }

        return {
            success: true,
            data: data.data,
        };
    } catch (error) {
        return {
            success: false,
            error: error.message,
        };
    }
}

/**
 * Check if the ReadVault server is reachable.
 *
 * @returns {Promise<Object>} Connection status.
 */
async function checkServer() {
    try {
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 5000);

        const response = await fetch(`${serverUrl}/api/stats`, {
            signal: controller.signal,
        });
        clearTimeout(timeout);

        if (!response.ok) {
            throw new Error(`Server returned ${response.status}`);
        }

        const data = await response.json();
        return {
            connected: true,
            stats: data.data,
        };
    } catch (error) {
        return {
            connected: false,
            error: error.message,
        };
    }
}

/**
 * Update the server URL.
 *
 * @param {string} url - New server URL.
 */
function setServerUrl(url) {
    // Remove trailing slash
    serverUrl = url.replace(/\/+$/, '');
    localStorage.setItem('readvault_server_url', serverUrl);
}

/**
 * Get the current server URL.
 *
 * @returns {string} Current server URL.
 */
function getServerUrl() {
    return serverUrl;
}

// Message handlers for popup communication
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    switch (message.type) {
        case 'SAVE_BOOKMARK':
            saveBookmark(message.data).then(sendResponse);
            return true; // Keep channel open for async response

        case 'CHECK_SERVER':
            checkServer().then(sendResponse);
            return true;

        case 'GET_SERVER_URL':
            sendResponse({ url: getServerUrl() });
            return false;

        case 'SET_SERVER_URL':
            setServerUrl(message.url);
            sendResponse({ success: true });
            return false;
    }
});
