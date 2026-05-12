async function createHttpError(res, fallbackMessage) {
    let detail = fallbackMessage;
    const contentType = res.headers.get('content-type') || '';

    if (contentType.includes('application/json')) {
        const data = await res.json().catch(() => null);
        if (data?.detail) {
            detail = data.detail;
        }
    } else {
        const text = await res.text().catch(() => '');
        if (text) {
            detail = text;
        }
    }

    const error = new Error(detail || fallbackMessage);
    error.status = res.status;
    return error;
}

// #region agent log
function __cfDebugLog(hypothesisId, location, message, data) {
    const ingestUrl = window.CF_DEBUG_INGEST_URL;
    if (!ingestUrl) return;

    try {
        fetch(ingestUrl, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'X-Debug-Session-Id': '1ee71b' },
            body: JSON.stringify({
                sessionId: '1ee71b',
                runId: 'pre-fix',
                hypothesisId,
                location,
                message,
                data,
                timestamp: Date.now()
            })
        }).catch(() => {});
    } catch (_) {}
}
// #endregion

function formatAuthError(error, mode) {
    const baseMessage = (error?.message || `${mode === 'login' ? 'Login' : 'Registration'} failed`).trim();
    const normalizedBase = baseMessage.endsWith('.') ? baseMessage : `${baseMessage}.`;

    if (baseMessage === 'Failed to fetch') {
        return 'Cannot reach backend server at http://localhost:8000. Start the backend and try again.';
    }

    if (error?.status >= 500) {
        return `${normalizedBase} Tip: this is a server error. Restart the backend and run "py -m pip install -r backend\\requirements.txt".`;
    }

    if (mode === 'login' && error?.status === 401) {
        return `${normalizedBase} Tip: use your exact email or username and verify your password (Caps Lock can cause this).`;
    }

    if (mode === 'register' && error?.status === 409) {
        return `${normalizedBase} Tip: use a different email or username, then try again.`;
    }

    if (error?.status === 422) {
        return `${normalizedBase} Tip: check all fields and make sure the email is valid.`;
    }

    return normalizedBase;
}

function clearAuthError(errorElementId) {
    const errorElement = document.getElementById(errorElementId);
    errorElement.textContent = '';
    errorElement.classList.remove('show');
}

function showAuthError(errorElementId, message) {
    const errorElement = document.getElementById(errorElementId);
    errorElement.textContent = message;
    errorElement.classList.add('show');
}

// Auth Module
const Auth = {
    async login(loginField, password) {
        try {
            const res = await fetch(`http://localhost:8000/api/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ login: loginField, password }),
            });
            if (!res.ok) {
                throw await createHttpError(res, 'Login failed');
            }
            const data = await res.json();
            localStorage.setItem('cf_token', data.token);
            localStorage.setItem('cf_user', JSON.stringify(data.user));
            App.showChat();
        } catch (e) {
            throw e;
        }
    },

    async register(email, username, password) {
        try {
            const res = await fetch(`http://localhost:8000/api/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, username, password }),
            });
            if (!res.ok) {
                throw await createHttpError(res, 'Registration failed');
            }
            const data = await res.json();
            localStorage.setItem('cf_token', data.token);
            localStorage.setItem('cf_user', JSON.stringify(data.user));
            App.showChat();
        } catch (e) {
            throw e;
        }
    },

    logout() {
        localStorage.removeItem('cf_token');
        localStorage.removeItem('cf_user');
        Socket.disconnect();
        App.showAuth();
    },

    getToken() {
        return localStorage.getItem('cf_token');
    },

    getUser() {
        const user = localStorage.getItem('cf_user');
        return user ? JSON.parse(user) : null;
    },

    isLoggedIn() {
        return !!this.getToken();
    }
};

// API Client Module
const Api = {
    async request(method, path, body = null, isFormData = false) {
        const token = Auth.getToken();
        const headers = {
            'Authorization': `Bearer ${token}`
        };

        if (!isFormData && body) {
            headers['Content-Type'] = 'application/json';
        }

        const options = {
            method,
            headers,
        };

        if (body && !isFormData) {
            options.body = JSON.stringify(body);
        } else if (body && isFormData) {
            options.body = body;
        }

        // #region agent log
        __cfDebugLog('H1', 'frontend/app.js:Api.request:pre', 'API request', {
            method,
            path,
            hasBody: !!body,
            isFormData: !!isFormData,
            hasToken: !!token
        });
        // #endregion

        const res = await fetch(`http://localhost:8000${path}`, options);

        // #region agent log
        __cfDebugLog('H1', 'frontend/app.js:Api.request:post', 'API response', {
            method,
            path,
            status: res.status,
            ok: res.ok
        });
        // #endregion
        if (!res.ok) {
            let detail = null;
            try {
                const error = await res.json();
                detail = error?.detail || null;
            } catch (_) {}
            // #region agent log
            __cfDebugLog('H1', 'frontend/app.js:Api.request:error', 'API error', {
                method,
                path,
                status: res.status,
                detail: detail ? String(detail).slice(0, 200) : null
            });
            // #endregion
            throw new Error(detail || `Request failed: ${res.status}`);
        }
        return await res.json();
    },

    async getUsers(page = 0) {
        return this.request('GET', `/api/users/?page=${page}&limit=20`);
    },

    async searchUsers(q) {
        return this.request('GET', `/api/users/search?q=${encodeURIComponent(q)}`);
    },

    async getConversations() {
        return this.request('GET', '/api/conversations/');
    },

    async createConversation(participantIds, name = null) {
        return this.request('POST', '/api/conversations/', {
            participant_ids: participantIds,
            name
        });
    },

    async getMessages(conversationId, page = 0) {
        return this.request('GET', `/api/messages/?conversation_id=${conversationId}&page=${page}`);
    },

    async sendMessage(conversationId, content, type = 'text') {
        return this.request('POST', '/api/messages/', {
            conversation_id: conversationId,
            content,
            type
        });
    },

    async editMessage(id, content) {
        return this.request('PATCH', `/api/messages/${id}`, { content });
    },

    async deleteMessage(id) {
        return this.request('DELETE', `/api/messages/${id}`);
    },

    async searchMessages(q, conversationId = null) {
        let path = `/api/messages/search?q=${encodeURIComponent(q)}`;
        if (conversationId) path += `&conversation_id=${conversationId}`;
        return this.request('GET', path);
    },

    async getAISuggestion(conversationId, partialText) {
        return this.request('POST', '/api/ai/suggest', {
            conversation_id: conversationId,
            partial_text: partialText
        });
    },

    async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        return this.request('POST', '/api/upload', formData, true);
    }
};

// WebSocket Module
const Socket = {
    ws: null,
    listeners: {},
    reconnectDelay: 3000,
    reconnecting: false,

    connect(token) {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        this.ws = new WebSocket(`${protocol}//localhost:8000/ws?token=${token}`);

        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.reconnecting = false;
        };

        this.ws.onmessage = (event) => {
            try {
                const message = JSON.parse(event.data);
                this.dispatch(message.type, message.data);
            } catch (e) {
                console.error('WebSocket message parse error:', e);
            }
        };

        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            if (!this.reconnecting) {
                this.reconnecting = true;
                setTimeout(() => {
                    if (Auth.isLoggedIn()) {
                        this.connect(Auth.getToken());
                    }
                }, this.reconnectDelay);
            }
        };

        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
        };
    },

    disconnect() {
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
        this.listeners = {};
    },

    sendTyping(conversationId) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify({
                type: 'typing',
                conversation_id: conversationId
            }));
        }
    },

    on(eventType, handler) {
        if (!this.listeners[eventType]) {
            this.listeners[eventType] = [];
        }
        this.listeners[eventType].push(handler);
    },

    dispatch(eventType, data) {
        if (this.listeners[eventType]) {
            this.listeners[eventType].forEach(handler => handler(data));
        }
    }
};

// Emoji Picker Module
const EmojiPicker = {
    isOpen: false,
    typingTimeout: null,

    init() {
        const emojis = {
            'Smileys': ['😀', '😃', '😄', '😁', '😆', '😅', '😂', '🤣', '😊', '😇', '🙂', '🙃', '😉', '😌', '😍', '🥰', '😘', '😗', '😚', '😙'],
            'Gestures': ['👋', '🤚', '🖐️', '✋', '🖖', '👌', '🤌', '🤏', '✌️', '🤞', '🫰', '🤟', '🤘', '🤙', '👍', '👎', '👊', '✊', '👏', '🙌'],
            'Objects': ['⚽', '🏀', '🏈', '⚾', '🥎', '🎾', '🏐', '🏉', '🥏', '🎳', '🏓', '🏸', '🏒', '🏑', '🥍', '🚗', '🚕', '🚙', '🚌', '🚎'],
            'Nature': ['🌲', '🌳', '🌴', '🌱', '🌿', '☘️', '🍀', '🎍', '🎎', '🎏', '🌾', '💐', '🌷', '🌹', '🥀', '🌺', '🌻', '🌞', '🌝', '🌛'],
            'Food': ['🍏', '🍎', '🍐', '🍊', '🍋', '🍌', '🍉', '🍇', '🍓', '🫐', '🍈', '🍒', '🍑', '🥭', '🍕', '🍔', '🍟', '🍗', '🌭', '🍖'],
            'Symbols': ['❤️', '🧡', '💛', '💚', '💙', '💜', '🖤', '🤍', '🤎', '💔', '💕', '💞', '💓', '💗', '💖', '💘', '💝', '💟', '⭐', '🌟']
        };

        const container = document.getElementById('emoji-picker');
        let html = '<div class="emoji-picker-search"><input type="text" placeholder="Search..." id="emoji-search"></div><div class="emoji-grid">';

        for (const [category, categoryEmojis] of Object.entries(emojis)) {
            categoryEmojis.forEach(emoji => {
                html += `<div class="emoji-item" data-emoji="${emoji}">${emoji}</div>`;
            });
        }

        html += '</div>';
        container.innerHTML = html;

        document.querySelectorAll('.emoji-item').forEach(item => {
            item.addEventListener('click', (e) => this.insertEmoji(e.target.dataset.emoji));
        });

        document.getElementById('emoji-search').addEventListener('input', (e) => this.filterEmojis(e.target.value));
        document.getElementById('emoji-btn').addEventListener('click', () => this.toggle());
        document.addEventListener('click', (e) => {
            if (!e.target.closest('#emoji-picker') && !e.target.closest('#emoji-btn')) {
                this.close();
            }
        });
    },

    toggle() {
        if (this.isOpen) {
            this.close();
        } else {
            this.open();
        }
    },

    open() {
        document.getElementById('emoji-picker').classList.remove('hidden');
        this.isOpen = true;
    },

    close() {
        document.getElementById('emoji-picker').classList.add('hidden');
        this.isOpen = false;
    },

    insertEmoji(emoji) {
        const input = document.getElementById('message-input');
        const start = input.selectionStart;
        const end = input.selectionEnd;
        const text = input.value;
        input.value = text.substring(0, start) + emoji + text.substring(end);
        input.focus();
        input.selectionStart = input.selectionEnd = start + emoji.length;
        this.close();
        input.dispatchEvent(new Event('input'));
    },

    filterEmojis(search) {
        const items = document.querySelectorAll('.emoji-item');
        items.forEach(item => {
            item.style.display = search === '' || item.dataset.emoji.includes(search) ? 'flex' : 'none';
        });
    }
};

// Sidebar Module
const Sidebar = {
    currentConversation: null,

    async init() {
        document.getElementById('theme-toggle').addEventListener('click', () => this.toggleTheme());
        document.getElementById('logout-btn').addEventListener('click', () => Auth.logout());
        document.getElementById('user-search').addEventListener('input', (e) => this.debounceSearch(e.target.value, 300));

        const user = Auth.getUser();
        document.getElementById('username-display').textContent = user.username;

        await this.refresh();

        Socket.on('message', () => this.refresh());
    },

    toggleTheme() {
        document.body.classList.toggle('light');
        localStorage.setItem('theme', document.body.classList.contains('light') ? 'light' : 'dark');
    },

    async debounceSearch(query, delay) {
        clearTimeout(this.searchTimeout);
        if (!query.trim()) {
            await this.refresh();
            return;
        }
        this.searchTimeout = setTimeout(async () => {
            try {
                const users = await Api.searchUsers(query);
                this.renderUserList(users);
            } catch (e) {
                console.error('Search error:', e);
            }
        }, delay);
    },

    async refresh() {
        try {
            const conversations = await Api.getConversations();
            this.renderConversationList(conversations);
        } catch (e) {
            console.error('Refresh error:', e);
        }
    },

    renderUserList(users) {
        const list = document.getElementById('user-list');
        list.innerHTML = users.map(user => `
            <div class="user-item" data-user-id="${user.id}">
                <div style="display: flex; align-items: center; gap: 8px;">
                    <div style="width: 8px; height: 8px; background-color: ${user.is_online ? 'var(--online)' : '#666'}; border-radius: 50%; margin-top: 2px;"></div>
                    <span>${user.username}</span>
                </div>
            </div>
        `).join('');

        list.querySelectorAll('.user-item').forEach(item => {
            item.addEventListener('click', async () => {
                const userId = parseInt(item.dataset.userId);
                try {
                    // #region agent log
                    __cfDebugLog('H2', 'frontend/app.js:Sidebar.userClick', 'User clicked to start DM', {
                        userId,
                        currentUserId: Auth.getUser()?.id || null
                    });
                    // #endregion
                    const conv = await Api.createConversation([userId]);
                    // #region agent log
                    __cfDebugLog('H2', 'frontend/app.js:Sidebar.userClick', 'Conversation created', {
                        convId: conv?.id ?? null
                    });
                    // #endregion
                    ChatPanel.open(conv.id);
                } catch (e) {
                    // #region agent log
                    __cfDebugLog('H2', 'frontend/app.js:Sidebar.userClick:error', 'Create/open conversation failed', {
                        message: String(e?.message || e).slice(0, 200)
                    });
                    // #endregion
                    console.error('Create conversation error:', e);
                }
            });
        });
    },

    renderConversationList(conversations) {
        const list = document.getElementById('conversation-list');
        list.innerHTML = conversations.map(conv => {
            const lastMsg = conv.last_message ? `${conv.last_message.content.substring(0, 30)}...` : 'No messages';
            const title = conv.name || 'DM';
            return `
                <div class="conversation-item ${this.currentConversation === conv.id ? 'active' : ''}" data-conv-id="${conv.id}">
                    <div style="font-weight: 500;">${title}</div>
                    <div style="font-size: 12px; color: var(--text-secondary);">${lastMsg}</div>
                </div>
            `;
        }).join('');

        list.querySelectorAll('.conversation-item').forEach(item => {
            item.addEventListener('click', () => {
                ChatPanel.open(parseInt(item.dataset.convId));
            });
        });
    }
};

// Chat Panel Module
const ChatPanel = {
    currentConversation: null,
    typingTimeout: null,
    typingIndicatorTimeout: null,

    async open(conversationId) {
        this.currentConversation = conversationId;
        Sidebar.currentConversation = conversationId;

        try {
            const messages = await Api.getMessages(conversationId, 0);
            this.renderMessages(messages);

            document.getElementById('empty-state').classList.add('hidden');
            document.getElementById('chat-content').classList.remove('hidden');

            document.getElementById('message-input').focus();
            document.getElementById('message-list').scrollTop = document.getElementById('message-list').scrollHeight;

            Socket.on('message', (data) => {
                if (data.conversation_id === conversationId) {
                    this.renderMessages([data]);
                }
            });

            Socket.on('message_deleted', (data) => {
                const msgEl = document.querySelector(`[data-message-id="${data.message_id}"]`);
                if (msgEl) {
                    msgEl.querySelector('.message-content').textContent = '[deleted]';
                    msgEl.querySelector('.message-content').classList.add('deleted');
                }
            });

            Socket.on('typing', (data) => {
                if (data.conversation_id === conversationId && data.user_id !== Auth.getUser().id) {
                    document.getElementById('typing-indicator').classList.remove('hidden');
                    clearTimeout(this.typingIndicatorTimeout);
                    this.typingIndicatorTimeout = setTimeout(() => {
                        document.getElementById('typing-indicator').classList.add('hidden');
                    }, 3000);
                }
            });

            await Sidebar.refresh();
        } catch (e) {
            console.error('Open conversation error:', e);
        }
    },

    renderMessages(messages) {
        const list = document.getElementById('message-list');
        const user = Auth.getUser();

        messages.forEach(msg => {
            const existing = document.querySelector(`[data-message-id="${msg.id}"]`);
            if (existing) return;

            const isOwn = msg.sender_id === user.id;
            const messageEl = document.createElement('div');
            messageEl.className = `message ${isOwn ? 'own' : ''}`;
            messageEl.dataset.messageId = msg.id;

            const content = msg.type === 'image' ?
                `<img src="${msg.content}" class="message-image" />` :
                (msg.is_deleted ? '[deleted]' : msg.content);

            const edited = msg.edited_at ? ' [edited]' : '';

            messageEl.innerHTML = `
                <div class="message-bubble">
                    ${content}
                    ${edited}
                </div>
                <div class="message-meta">${new Date(msg.created_at).toLocaleTimeString()}</div>
            `;

            list.appendChild(messageEl);
        });

        list.scrollTop = list.scrollHeight;
    },

    async sendMessage() {
        const input = document.getElementById('message-input');
        const content = input.value.trim();

        if (!content && !this.currentFile) return;

        try {
            if (this.currentFile) {
                const uploadRes = await Api.uploadFile(this.currentFile);
                await Api.sendMessage(this.currentConversation, uploadRes.url, 'image');
                this.currentFile = null;
            } else {
                await Api.sendMessage(this.currentConversation, content);
            }
            input.value = '';
            input.style.height = 'auto';
        } catch (e) {
            console.error('Send message error:', e);
        }
    },

    async deleteMessage(messageId) {
        if (confirm('Delete this message?')) {
            try {
                await Api.deleteMessage(messageId);
            } catch (e) {
                console.error('Delete error:', e);
            }
        }
    }
};

// App Main Module
const App = {
    async init() {
        document.getElementById('auth-view').classList.remove('hidden');
        document.getElementById('chat-view').classList.add('hidden');

        const theme = localStorage.getItem('theme');
        if (theme === 'light') {
            document.body.classList.add('light');
        }

        // Tab switching
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));
                btn.classList.add('active');
                document.querySelector(`[data-form="${btn.dataset.tab}"]`).classList.add('active');
                clearAuthError('login-auth-error');
                clearAuthError('register-auth-error');
            });
        });

        // Login form
        document.getElementById('login-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            clearAuthError('login-auth-error');
            try {
                const login = document.getElementById('login-input').value;
                const password = document.getElementById('login-password').value;
                await Auth.login(login, password);
            } catch (e) {
                showAuthError('login-auth-error', formatAuthError(e, 'login'));
            }
        });

        // Register form
        document.getElementById('register-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            clearAuthError('register-auth-error');
            try {
                const email = document.getElementById('register-email').value;
                const username = document.getElementById('register-username').value;
                const password = document.getElementById('register-password').value;
                await Auth.register(email, username, password);
            } catch (e) {
                showAuthError('register-auth-error', formatAuthError(e, 'register'));
            }
        });

        if (Auth.isLoggedIn()) {
            this.showChat();
        }
    },

    showAuth() {
        document.getElementById('auth-view').classList.remove('hidden');
        document.getElementById('chat-view').classList.add('hidden');
    },

    async showChat() {
        document.getElementById('auth-view').classList.add('hidden');
        document.getElementById('chat-view').classList.remove('hidden');

        EmojiPicker.init();
        await Sidebar.init();

        Socket.connect(Auth.getToken());

        // Message input handlers
        const input = document.getElementById('message-input');
        input.addEventListener('input', function() {
            this.style.height = 'auto';
            this.style.height = Math.min(this.scrollHeight, 120) + 'px';
        });

        input.addEventListener('keydown', (e) => {
            if ((e.key === 'Enter' && !e.shiftKey && !e.ctrlKey) || (e.key === 'Enter' && e.ctrlKey)) {
                e.preventDefault();
                ChatPanel.sendMessage();
            }
        });

        document.getElementById('send-btn').addEventListener('click', () => ChatPanel.sendMessage());

        // File upload
        document.getElementById('attach-btn').addEventListener('click', () => {
            document.getElementById('file-input').click();
        });

        document.getElementById('file-input').addEventListener('change', (e) => {
            const file = e.target.files[0];
            if (file) {
                if (file.size > 5 * 1024 * 1024) {
                    alert('File too large (max 5 MB)');
                    return;
                }
                ChatPanel.currentFile = file;
                alert('Image selected. Send to upload.');
            }
        });

        // AI suggestion
        document.getElementById('ai-suggest-btn').addEventListener('click', async () => {
            const input = document.getElementById('message-input');
            const btn = document.getElementById('ai-suggest-btn');
            btn.disabled = true;
            btn.textContent = '⏳';

            try {
                const res = await Api.getAISuggestion(ChatPanel.currentConversation, input.value);
                if (res.suggestion) {
                    const suggestion = document.getElementById('ai-suggestion');
                    suggestion.textContent = res.suggestion;
                    suggestion.classList.remove('hidden');
                } else {
                    alert('AI suggestions not configured');
                }
            } catch (e) {
                console.error('AI suggestion error:', e);
            } finally {
                btn.disabled = false;
                btn.textContent = '✨';
            }
        });

        // Typing indicator
        input.addEventListener('input', () => {
            if (ChatPanel.currentConversation) {
                Socket.sendTyping(ChatPanel.currentConversation);
            }
        });
    }
};

// Initialize app on load
document.addEventListener('DOMContentLoaded', () => App.init());
