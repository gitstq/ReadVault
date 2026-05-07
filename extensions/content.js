/**
 * ReadVault Browser Extension - Content Script
 *
 * Runs on every page. Provides keyboard shortcut support
 * and can extract page metadata for the popup.
 */

// Listen for messages from popup or background
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.type === 'GET_PAGE_INFO') {
        // Extract page metadata
        const pageInfo = {
            url: window.location.href,
            title: document.title,
            description: getMetaDescription(),
            author: getMetaAuthor(),
            // Get selected text if any
            selectedText: window.getSelection().toString().trim(),
        };
        sendResponse(pageInfo);
        return false;
    }
});

/**
 * Get the meta description of the current page.
 *
 * @returns {string} Meta description content.
 */
function getMetaDescription() {
    const meta = document.querySelector('meta[name="description"]');
    return meta ? meta.getAttribute('content') : '';
}

/**
 * Get the meta author of the current page.
 *
 * @returns {string} Meta author content.
 */
function getMetaAuthor() {
    const meta = document.querySelector('meta[name="author"]');
    return meta ? meta.getAttribute('content') : '';
}

// Keyboard shortcut: Alt+S to save current page
document.addEventListener('keydown', (e) => {
    if (e.altKey && e.key === 's') {
        e.preventDefault();
        chrome.runtime.sendMessage({
            type: 'SAVE_BOOKMARK',
            data: {
                url: window.location.href,
                title: document.title,
            },
        });
    }
});
