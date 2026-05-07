/**
 * ReadVault Browser Extension - Popup Script
 *
 * Handles the popup UI interactions including saving bookmarks,
 * displaying status, and managing server settings.
 */

document.addEventListener('DOMContentLoaded', () => {
    const pageTitle = document.getElementById('page-title');
    const pageUrl = document.getElementById('page-url');
    const saveBtn = document.getElementById('save-btn');
    const statusEl = document.getElementById('status');
    const settingsToggle = document.getElementById('settings-toggle');
    const settingsPanel = document.getElementById('settings-panel');
    const serverUrlInput = document.getElementById('server-url');
    const settingsSave = document.getElementById('settings-save');
    const settingsCancel = document.getElementById('settings-cancel');

    // Get current tab info
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
        const tab = tabs[0];
        if (tab) {
            pageTitle.textContent = tab.title || 'Untitled';
            pageUrl.textContent = tab.url || '';
        }
    });

    // Check server connection
    chrome.runtime.sendMessage({ type: 'CHECK_SERVER' }, (response) => {
        if (response && response.connected) {
            saveBtn.disabled = false;
        } else {
            saveBtn.disabled = true;
            showStatus('error', `Cannot connect to server. Check settings.`);
        }
    });

    // Load server URL
    chrome.runtime.sendMessage({ type: 'GET_SERVER_URL' }, (response) => {
        if (response && response.url) {
            serverUrlInput.value = response.url;
        }
    });

    // Save bookmark
    saveBtn.addEventListener('click', () => {
        chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
            const tab = tabs[0];
            if (!tab || !tab.url) {
                showStatus('error', 'Cannot read page information.');
                return;
            }

            // Don't save browser internal pages
            if (tab.url.startsWith('chrome://') || tab.url.startsWith('about:')) {
                showStatus('error', 'Cannot save browser internal pages.');
                return;
            }

            saveBtn.disabled = true;
            saveBtn.textContent = 'Saving...';
            showStatus('loading', 'Saving bookmark...');

            chrome.runtime.sendMessage({
                type: 'SAVE_BOOKMARK',
                data: {
                    url: tab.url,
                    title: tab.title,
                },
            }, (response) => {
                saveBtn.disabled = false;

                if (response && response.success) {
                    const isNew = response.data.is_new;
                    saveBtn.textContent = isNew ? 'Saved!' : 'Already Saved';
                    showStatus('success', isNew
                        ? 'Bookmark saved successfully!'
                        : 'This page is already in your library.');

                    // Reset button after delay
                    setTimeout(() => {
                        saveBtn.textContent = 'Save to ReadVault';
                        statusEl.style.display = 'none';
                    }, 3000);
                } else {
                    saveBtn.textContent = 'Save to ReadVault';
                    const errorMsg = response ? response.error : 'Unknown error';
                    showStatus('error', `Failed to save: ${errorMsg}`);
                }
            });
        });
    });

    // Settings toggle
    settingsToggle.addEventListener('click', () => {
        settingsPanel.classList.toggle('visible');
    });

    settingsCancel.addEventListener('click', () => {
        settingsPanel.classList.remove('visible');
    });

    settingsSave.addEventListener('click', () => {
        const url = serverUrlInput.value.trim();
        if (!url) {
            showStatus('error', 'Server URL is required.');
            return;
        }

        chrome.runtime.sendMessage({
            type: 'SET_SERVER_URL',
            url: url,
        }, () => {
            settingsPanel.classList.remove('visible');
            showStatus('success', 'Server URL updated. Reopen popup to apply.');

            // Re-check connection
            chrome.runtime.sendMessage({ type: 'CHECK_SERVER' }, (response) => {
                if (response && response.connected) {
                    saveBtn.disabled = false;
                }
            });
        });
    });

    /**
     * Show a status message.
     *
     * @param {string} type - Status type: 'success', 'error', 'loading'.
     * @param {string} message - Status message text.
     */
    function showStatus(type, message) {
        statusEl.className = `status ${type}`;
        statusEl.textContent = message;
    }
});
