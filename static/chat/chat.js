class Chat {
    constructor() {
        this.chatBox = document.getElementById('chat-box');
        this.chatForm = document.getElementById('chat-form');
        this.chatInput = document.getElementById('chat-input');
        this.fileInput = document.getElementById('file-input');
        this.attachBtn = document.getElementById('attach-btn');
        this.sendBtn = document.querySelector('.send-btn');

        this.csrfToken = CSRF_TOKEN;
        this.chatUserId = CHAT_USER_ID;
        this.currentUserId = CURRENT_USER_ID;

        this.socket = null;
        this.isConnected = false;

        this.init();
    }

    init() {
        this.setupEventListeners();
        this.initSubscriptionButtons();
        this.connectWebSocket();
        this.scrollToBottom();
    }

    setupEventListeners() {
        // Отправка формы
        this.chatForm.addEventListener('submit', (e) => {
            e.preventDefault();
            this.sendMessage();
        });

        // Прикрепление файлов
        this.attachBtn.addEventListener('click', () => {
            this.fileInput.click();
        });

        this.fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.chatInput.focus();
            }
        });

        // Enter для отправки, Shift+Enter для новой строки
        this.chatInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Автофокус на инпуте
        this.chatInput.focus();
    }

    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/chat/${this.chatUserId}/`;

        try {
            this.socket = new WebSocket(wsUrl);

            this.socket.onopen = () => {
                console.log('WebSocket connected');
                this.isConnected = true;
            };

            this.socket.onmessage = (e) => {
                const data = JSON.parse(e.data);
                this.handleWebSocketMessage(data);
            };

            this.socket.onclose = () => {
                console.log('WebSocket disconnected');
                this.isConnected = false;
                // Попытка переподключения через 3 секунды
                setTimeout(() => this.connectWebSocket(), 3000);
            };

            this.socket.onerror = (error) => {
                console.error('WebSocket error:', error);
                this.isConnected = false;
            };

        } catch (error) {
            console.error('WebSocket connection failed:', error);
        }
    }

    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'chat_message':
                this.appendMessage(data.message, true);
                break;
            case 'message_status':
                this.updateMessageStatus(data.message_id, data.status);
                break;
            case 'user_typing':
                this.showTypingIndicator(data.user_id, data.typing);
                break;
            case 'error':
                console.error('WebSocket error:', data.message);
                break;
        }
    }

    async sendMessage() {
        const content = this.chatInput.value.trim();
        const file = this.fileInput.files[0];

        if (!content && !file) {
            return;
        }

        // Блокируем кнопку отправки
        this.sendBtn.disabled = true;
        this.sendBtn.textContent = '...';

        const formData = new FormData();
        if (content) formData.append('content', content);
        if (file) formData.append('file', file);

        try {
            const response = await fetch(`/users/chat/${this.chatUserId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.csrfToken,
                },
                body: formData
            });

            if (response.ok) {
                const messageData = await response.json();

                // Очищаем форму
                this.chatInput.value = '';
                this.fileInput.value = '';

                // Добавляем сообщение в чат
                this.appendMessage(messageData, false);

                // Отправляем через WebSocket если подключен
                if (this.isConnected) {
                    this.socket.send(JSON.stringify({
                        type: 'new_message',
                        message: messageData
                    }));
                }

            } else {
                throw new Error('Failed to send message');
            }

        } catch (error) {
            console.error('Error sending message:', error);
            alert('Ошибка отправки сообщения. Попробуйте снова.');

            // Показываем сообщение локально при ошибке
            if (content || file) {
                this.appendMessage({
                    id: 'temp_' + Date.now(),
                    content: content,
                    file_url: file ? URL.createObjectURL(file) : null,
                    sender: this.currentUserId,
                    timestamp: new Date().toLocaleTimeString('ru-RU', {
                        hour: '2-digit',
                        minute: '2-digit'
                    }),
                    status: 'error'
                }, false);
            }

        } finally {
            // Разблокируем кнопку отправки
            this.sendBtn.disabled = false;
            this.sendBtn.textContent = '➤';
        }
    }

    appendMessage(messageData, isReceived) {
        // Убираем индикатор набора текста
        this.hideTypingIndicator();

        // Убираем placeholder "нет сообщений"
        const noMessages = this.chatBox.querySelector('.no-messages');
        if (noMessages) {
            noMessages.remove();
        }

        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isReceived ? 'received' : 'sent'}`;
        messageDiv.dataset.messageId = messageData.id;

        const isCurrentUser = messageData.sender === this.currentUserId;

        let fileHtml = '';
        if (messageData.file_url) {
            const isVideo = messageData.file_url.toLowerCase().match(/\.(mp4|webm|ogg)$/);
            if (isVideo) {
                fileHtml = `
                    <div class="message-file">
                        <video controls class="media-content">
                            <source src="${messageData.file_url}" type="video/mp4">
                            Ваш браузер не поддерживает видео.
                        </video>
                    </div>
                `;
            } else {
                fileHtml = `
                    <div class="message-file">
                        <img src="${messageData.file_url}" alt="file" class="media-content">
                    </div>
                `;
            }
        }

        messageDiv.innerHTML = `
            ${isReceived ? `
                <img src="${messageData.sender_avatar || '/static/images/default_avatar.png'}"
                     class="message-avatar"
                     alt="avatar"
                     onerror="this.src='/static/images/default_avatar.png'">
            ` : ''}

            <div class="message-bubble">
                ${isReceived ? `
                    <div class="message-author">
                        @${messageData.sender_username}
                        ${messageData.sender_verified ? '<img class="verified-badge" src="/static/images/verified.png" alt="✓">' : ''}
                    </div>
                ` : ''}

                ${messageData.content ? `<p>${this.escapeHtml(messageData.content)}</p>` : ''}

                ${fileHtml}

                <span class="time">
                    ${messageData.timestamp}
                    ${!isReceived ? `<span class="message-status">${messageData.status || 'sent'}</span>` : ''}
                </span>
            </div>

            ${!isReceived ? `
                <img src="${messageData.sender_avatar || '/static/images/default_avatar.png'}"
                     class="message-avatar"
                     alt="avatar"
                     onerror="this.src='/static/images/default_avatar.png'">
            ` : ''}
        `;

        // Добавляем в начало для новых сообщений
        this.chatBox.insertBefore(messageDiv, this.chatBox.firstChild);

        // Прокручиваем к новому сообщению
        this.scrollToBottom();

        // Анимация появления
        this.animateMessage(messageDiv);
    }

    animateMessage(messageElement) {
        messageElement.style.opacity = '0';
        messageElement.style.transform = 'translateY(20px)';

        requestAnimationFrame(() => {
            messageElement.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
            messageElement.style.opacity = '1';
            messageElement.style.transform = 'translateY(0)';
        });
    }

    scrollToBottom() {
        requestAnimationFrame(() => {
            this.chatBox.scrollTop = this.chatBox.scrollHeight;
        });
    }

    updateMessageStatus(messageId, status) {
        const messageElement = this.chatBox.querySelector(`[data-message-id="${messageId}"]`);
        if (messageElement) {
            const statusElement = messageElement.querySelector('.message-status');
            if (statusElement) {
                statusElement.textContent = status;
            }
        }
    }

    showTypingIndicator(userId, isTyping) {
        // Реализация индикатора набора текста
        // Можно добавить позже
    }

    hideTypingIndicator() {
        const typingIndicator = this.chatBox.querySelector('.typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    initSubscriptionButtons() {
        const buttonsContainer = document.getElementById(`subscribe-buttons-${this.chatUserId}`);
        if (!buttonsContainer) return;

        // Загружаем статус подписки
        this.loadSubscriptionStatus(buttonsContainer);
    }

    async loadSubscriptionStatus(container) {
        try {
            const response = await fetch(`/users/subscription-status/${this.chatUserId}/`);
            if (response.ok) {
                const data = await response.json();
                this.renderSubscriptionButtons(container, data.is_subscribed);
            }
        } catch (error) {
            console.error('Error loading subscription status:', error);
            this.renderSubscriptionButtons(container, false);
        }
    }

    renderSubscriptionButtons(container, isSubscribed) {
        if (isSubscribed) {
            container.innerHTML = `
                <button class="unsubscribe-btn" onclick="chat.toggleSubscription(false)">
                    ✓ Подписан
                </button>
            `;
        } else {
            container.innerHTML = `
                <button class="subscribe-btn" onclick="chat.toggleSubscription(true)">
                    Подписаться
                </button>
            `;
        }
    }

    async toggleSubscription(subscribe) {
        try {
            const response = await fetch(`/users/toggle-subscription/${this.chatUserId}/`, {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.csrfToken,
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ subscribe: subscribe })
            });

            if (response.ok) {
                const data = await response.json();
                this.loadSubscriptionStatus(
                    document.getElementById(`subscribe-buttons-${this.chatUserId}`)
                );
            }
        } catch (error) {
            console.error('Error toggling subscription:', error);
            alert('Ошибка изменения подписки');
        }
    }
}

// Инициализация чата когда DOM загружен
document.addEventListener('DOMContentLoaded', () => {
    window.chat = new Chat();
});

// Обработка закрытия страницы
window.addEventListener('beforeunload', () => {
    if (window.chat && window.chat.socket) {
        window.chat.socket.close();
    }
});