/**
 * ReadVault - Frontend Application Logic
 *
 * Handles bookmark management, search, highlights, theme switching,
 * and browser extension communication using vanilla JavaScript.
 */

(function () {
    'use strict';

    // ===== State Management =====
    const state = {
        theme: localStorage.getItem('rv-theme') || 'light',
        currentPath: window.location.pathname,
    };

    // ===== Theme Management =====
    function initTheme() {
        applyTheme(state.theme);
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        state.theme = theme;
        localStorage.setItem('rv-theme', theme);

        // Update theme toggle button icon
        const btn = document.getElementById('theme-toggle');
        if (btn) {
            btn.textContent = theme === 'dark' ? '\u2600' : '\u263E';
            btn.title = theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';
        }
    }

    function toggleTheme() {
        const newTheme = state.theme === 'dark' ? 'light' : 'dark';
        applyTheme(newTheme);

        // Persist to server
        fetch('/api/settings', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ theme: newTheme }),
        }).catch(() => { /* Silent fail for theme persistence */ });
    }

    // ===== Toast Notifications =====
    function showToast(message, type = 'info', duration = 3000) {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }, duration);
    }

    // ===== API Helper =====
    async function api(endpoint, options = {}) {
        const url = endpoint.startsWith('http') ? endpoint : `/api${endpoint}`;
        const config = {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        };

        if (config.body && typeof config.body === 'object') {
            config.body = JSON.stringify(config.body);
        }

        try {
            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `HTTP ${response.status}`);
            }

            return data;
        } catch (error) {
            showToast(error.message, 'error');
            throw error;
        }
    }

    // ===== Mobile Sidebar =====
    function initSidebar() {
        const toggle = document.getElementById('menu-toggle');
        const sidebar = document.getElementById('sidebar');
        const overlay = document.getElementById('sidebar-overlay');

        if (toggle && sidebar) {
            toggle.addEventListener('click', () => {
                sidebar.classList.toggle('open');
                if (overlay) overlay.classList.toggle('hidden');
            });
        }

        if (overlay) {
            overlay.addEventListener('click', () => {
                sidebar.classList.remove('open');
                overlay.classList.add('hidden');
            });
        }

        // Close sidebar on navigation (mobile)
        document.querySelectorAll('.nav-item').forEach(item => {
            item.addEventListener('click', () => {
                if (window.innerWidth <= 768) {
                    sidebar.classList.remove('open');
                    if (overlay) overlay.classList.add('hidden');
                }
            });
        });
    }

    // ===== Bookmark Actions =====
    async function toggleArchive(bookmarkId) {
        try {
            const result = await api(`/bookmarks/${bookmarkId}/archive`, { method: 'POST' });
            showToast(result.data.is_archived ? 'Archived' : 'Unarchived', 'success');

            // Reload page or update UI
            setTimeout(() => window.location.reload(), 500);
        } catch (e) { /* Error already shown */ }
    }

    async function toggleFavorite(bookmarkId) {
        try {
            const result = await api(`/bookmarks/${bookmarkId}/favorite`, { method: 'POST' });

            // Update star icon
            const btn = document.querySelector(`[data-favorite-id="${bookmarkId}"]`);
            if (btn) {
                btn.textContent = result.data.is_favorite ? '\u2605' : '\u2606';
                btn.style.color = result.data.is_favorite ? '#f59e0b' : '';
            }
        } catch (e) { /* Error already shown */ }
    }

    async function deleteBookmark(bookmarkId) {
        if (!confirm('Are you sure you want to delete this bookmark?')) return;

        try {
            await api(`/bookmarks/${bookmarkId}`, { method: 'DELETE' });
            showToast('Bookmark deleted', 'success');
            setTimeout(() => window.location.href = '/', 500);
        } catch (e) { /* Error already shown */ }
    }

    async function refreshBookmark(bookmarkId) {
        try {
            const result = await api(`/bookmarks/${bookmarkId}/refresh`, { method: 'POST' });
            if (result.data.refreshed) {
                showToast('Content refreshed', 'success');
                setTimeout(() => window.location.reload(), 500);
            }
        } catch (e) { /* Error already shown */ }
    }

    // ===== Tag Management =====
    function initTagInput() {
        const wrapper = document.getElementById('tag-input-wrapper');
        if (!wrapper) return;

        const input = wrapper.querySelector('input');
        const hiddenInput = document.getElementById('tags-hidden');
        let tags = [];

        // Parse existing tags
        if (hiddenInput && hiddenInput.value) {
            tags = hiddenInput.value.split(',').filter(Boolean);
            tags.forEach(t => addTagChip(t));
        }

        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ',') {
                e.preventDefault();
                const value = input.value.trim().replace(/,/g, '');
                if (value && !tags.includes(value)) {
                    tags.push(value);
                    addTagChip(value);
                    input.value = '';
                    updateHiddenInput();
                }
            }

            if (e.key === 'Backspace' && !input.value && tags.length) {
                const removed = tags.pop();
                const chip = wrapper.querySelector(`[data-tag="${removed}"]`);
                if (chip) chip.remove();
                updateHiddenInput();
            }
        });

        function addTagChip(name) {
            const chip = document.createElement('span');
            chip.className = 'tag';
            chip.dataset.tag = name;
            chip.innerHTML = `${escapeHtml(name)} <span class="tag-remove" data-tag="${escapeHtml(name)}">&times;</span>`;
            wrapper.insertBefore(chip, input);
        }

        function updateHiddenInput() {
            if (hiddenInput) {
                hiddenInput.value = tags.join(',');
            }
        }

        wrapper.addEventListener('click', (e) => {
            const removeBtn = e.target.closest('.tag-remove');
            if (removeBtn) {
                const tagName = removeBtn.dataset.tag;
                tags = tags.filter(t => t !== tagName);
                removeBtn.parentElement.remove();
                updateHiddenInput();
            }
            input.focus();
        });
    }

    // ===== Highlight Management =====
    function initHighlights() {
        const content = document.getElementById('read-content');
        if (!content) return;

        let selection = null;

        content.addEventListener('mouseup', () => {
            const sel = window.getSelection();
            if (sel && sel.toString().trim().length > 0) {
                selection = {
                    text: sel.toString().trim(),
                    range: sel.getRangeAt(0).cloneRange(),
                };
                showHighlightPopup(selection);
            }
        });

        content.addEventListener('mousedown', (e) => {
            if (!e.target.closest('.highlight-popup')) {
                hideHighlightPopup();
            }
        });
    }

    function showHighlightPopup(selection) {
        hideHighlightPopup();

        const popup = document.createElement('div');
        popup.className = 'highlight-popup';
        popup.style.cssText = `
            position: fixed;
            background: var(--bg-primary);
            border: 1px solid var(--border-primary);
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            padding: 8px;
            display: flex;
            gap: 4px;
            z-index: 100;
        `;

        const colors = [
            { name: 'yellow', color: '#fbbf24' },
            { name: 'green', color: '#10b981' },
            { name: 'blue', color: '#3b82f6' },
            { name: 'pink', color: '#ec4899' },
            { name: 'orange', color: '#f97316' },
        ];

        colors.forEach(c => {
            const btn = document.createElement('button');
            btn.style.cssText = `
                width: 24px; height: 24px; border-radius: 50%;
                background: ${c.color}; border: 2px solid transparent;
                cursor: pointer;
            `;
            btn.title = `Highlight ${c.name}`;
            btn.addEventListener('click', () => saveHighlight(selection, c.color, c.name));
            popup.appendChild(btn);
        });

        document.body.appendChild(popup);

        // Position near selection
        const range = selection.range;
        const rect = range.getBoundingClientRect();
        popup.style.top = `${rect.top - 40 + window.scrollY}px`;
        popup.style.left = `${rect.left + rect.width / 2 - 60 + window.scrollX}px`;
    }

    function hideHighlightPopup() {
        const existing = document.querySelector('.highlight-popup');
        if (existing) existing.remove();
    }

    async function saveHighlight(selection, color, colorName) {
        const bookmarkId = document.body.dataset.bookmarkId;
        if (!bookmarkId) return;

        try {
            await api(`/bookmarks/${bookmarkId}/highlights`, {
                method: 'POST',
                body: {
                    text: selection.text,
                    color: color,
                    start_offset: 0,
                    end_offset: 0,
                },
            });

            // Apply visual highlight
            const range = selection.range;
            const span = document.createElement('span');
            span.className = `highlight highlight-${colorName}`;
            range.surroundContents(span);

            showToast('Highlight saved', 'success');
        } catch (e) { /* Error already shown */ }

        hideHighlightPopup();
    }

    // ===== Search Functionality =====
    function initSearch() {
        const searchInput = document.getElementById('search-input');
        const searchClear = document.getElementById('search-clear');
        const searchForm = document.getElementById('search-form');

        if (!searchInput) return;

        // Live search suggestions
        let debounceTimer;
        searchInput.addEventListener('input', () => {
            clearTimeout(debounceTimer);
            const query = searchInput.value.trim();

            if (searchClear) {
                searchClear.classList.toggle('visible', query.length > 0);
            }

            if (query.length >= 2) {
                debounceTimer = setTimeout(() => showSuggestions(query), 300);
            } else {
                hideSuggestions();
            }
        });

        if (searchClear) {
            searchClear.addEventListener('click', () => {
                searchInput.value = '';
                searchClear.classList.remove('visible');
                hideSuggestions();
                searchInput.focus();
            });
        }

        // Close suggestions on click outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.search-box')) {
                hideSuggestions();
            }
        });
    }

    async function showSuggestions(query) {
        try {
            const result = await api(`/search/suggestions?q=${encodeURIComponent(query)}`);
            const suggestions = result.data.suggestions;

            if (suggestions.length === 0) {
                hideSuggestions();
                return;
            }

            let dropdown = document.getElementById('search-suggestions');
            if (!dropdown) {
                dropdown = document.createElement('div');
                dropdown.id = 'search-suggestions';
                dropdown.style.cssText = `
                    position: absolute; top: 100%; left: 0; right: 0;
                    background: var(--bg-primary); border: 1px solid var(--border-primary);
                    border-radius: 0 0 8px 8px; box-shadow: var(--shadow-md);
                    max-height: 200px; overflow-y: auto; z-index: 60;
                `;
                document.querySelector('.search-box').appendChild(dropdown);
            }

            dropdown.innerHTML = suggestions.map(s => `
                <div class="search-suggestion" style="padding: 8px 14px; cursor: pointer; font-size: 14px; color: var(--text-secondary);"
                     onmouseover="this.style.background='var(--bg-hover)'"
                     onmouseout="this.style.background='transparent'"
                     onclick="document.getElementById('search-input').value='${escapeHtml(s)}';document.getElementById('search-form').submit();">
                    ${escapeHtml(s)}
                </div>
            `).join('');
        } catch (e) {
            hideSuggestions();
        }
    }

    function hideSuggestions() {
        const dropdown = document.getElementById('search-suggestions');
        if (dropdown) dropdown.remove();
    }

    // ===== Keyboard Shortcuts =====
    function initKeyboardShortcuts() {
        document.addEventListener('keydown', (e) => {
            // Ctrl/Cmd + K: Focus search
            if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
                e.preventDefault();
                const searchInput = document.getElementById('search-input');
                if (searchInput) searchInput.focus();
            }

            // Escape: Close modals/popups
            if (e.key === 'Escape') {
                hideHighlightPopup();
                hideSuggestions();
                const modal = document.querySelector('.modal-overlay');
                if (modal) modal.remove();
            }
        });
    }

    // ===== Utility Functions =====
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function formatDate(dateStr) {
        if (!dateStr) return '';
        const date = new Date(dateStr);
        const now = new Date();
        const diff = now - date;
        const seconds = Math.floor(diff / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);

        if (seconds < 60) return 'just now';
        if (minutes < 60) return `${minutes}m ago`;
        if (hours < 24) return `${hours}h ago`;
        if (days < 30) return `${days}d ago`;
        return date.toLocaleDateString();
    }

    // ===== PWA Service Worker Registration =====
    function initPWA() {
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js').catch(() => {
                // Service worker registration failed silently
            });
        }
    }

    // ===== Initialization =====
    function init() {
        initTheme();
        initSidebar();
        initTagInput();
        initHighlights();
        initSearch();
        initKeyboardShortcuts();
        initPWA();

        // Theme toggle button
        const themeToggle = document.getElementById('theme-toggle');
        if (themeToggle) {
            themeToggle.addEventListener('click', toggleTheme);
        }

        // Global click handlers for data attributes
        document.addEventListener('click', (e) => {
            const target = e.target.closest('[data-action]');
            if (!target) return;

            const action = target.dataset.action;
            const id = target.dataset.id;

            switch (action) {
                case 'archive':
                    e.preventDefault();
                    toggleArchive(id);
                    break;
                case 'favorite':
                    e.preventDefault();
                    toggleFavorite(id);
                    break;
                case 'delete':
                    e.preventDefault();
                    deleteBookmark(id);
                    break;
                case 'refresh':
                    e.preventDefault();
                    refreshBookmark(id);
                    break;
            }
        });
    }

    // Run on DOM ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

    // Expose public API for inline event handlers
    window.ReadVault = {
        api,
        showToast,
        toggleTheme,
        escapeHtml,
        formatDate,
    };
})();
