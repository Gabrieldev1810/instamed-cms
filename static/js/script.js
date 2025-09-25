document.addEventListener('DOMContentLoaded', () => {
    const messagesDiv = document.getElementById('messages');
    const textInput = document.getElementById('chat_prompt');
    const sendButton = document.getElementById('button_send');
    const microphoneButton = document.getElementById('button_microphone');
    const uploadImageButton = document.getElementById('button_upload_photo');    
    const phoneNumberInput = document.getElementById('input_phone');    
    const callButton = document.getElementById('button_call');
    const audioToggle = document.getElementById('toggle_audio');
    const statusDisplay = document.getElementById('display_status');
    const imageUploadInput = document.getElementById('upload_image');
    const imagePreviewArea = document.getElementById('preview_image');    
    const audioPlayer = document.getElementById('audio-player');    
    const typingIndicator = document.getElementById('typing-indicator');

    const socket = io();
    const CALL_ENDPOINT = '/call';

    // --- STATE MANAGEMENT ---
    let isConversationActive = false;
    let isAssistantSpeaking = false;
    let mediaRecorder;
    let audioChunks = [];
    let currentStream;
    let silenceTimer;
    let hasSpeechStarted = false;
    let uploadedImageFiles = [];
    let uploadedImageURLs = [];
    let messageIdCounter = 0;
    let audioQueue = [];
    let isPlayingFromQueue = false;
    let dynamicSilenceThreshold = 20;

    // NEW: Web Voice Session Management
    let isVoiceSession = false;
    let voiceSessionStartTime = null;
    let voiceInactivityTimer = null;
    const VOICE_SESSION_TIMEOUT = 300000; // 5 minutes

    // --- SOCKET.IO EVENT HANDLERS ---
    socket.on('connect', () => {
        console.log('Connected');
        statusDisplay.textContent = 'Connected, ready...';
    });

    socket.on('hang_up_call', () => {
        console.log("Received hang_up_call event from server. Ending conversation.");
        if (isConversationActive) {
            stopConversation("server_request");
        }
    });

    socket.on('disconnect', () => {
        console.log('Disconnected from server');
        statusDisplay.textContent = 'Disconnected';
        stopConversation("disconnected");
    });

    socket.on('status_update', (data) => {
        statusDisplay.textContent = data.status;
    });

    socket.on('transcription_update', (data) => {
        const userMessage = document.getElementById(`user-message-${messageIdCounter}`);
        if (userMessage) {
            const textElement = userMessage.querySelector('.text-content');
            if (textElement) {
                textElement.innerText = data.transcribed_text;
            }
        }
        resetVoiceInactivityTimer(); // Reset inactivity timer on voice activity
    });

    // NEW: Enhanced scheduling update handler
    socket.on('scheduling_update', function(data) {
        console.log('Scheduling update received:', data);
        
        if (data.success) {
            showSchedulingNotification(data);
            
            // If it's a voice interaction, announce the scheduling success
            if (data.details && data.details.interaction_type === 'voice') {
                announceSchedulingSuccess(data);
            }
        }
    });

    // NEW: Session end acknowledgment
    socket.on('session_end_acknowledged', function(data) {
        console.log('Session end acknowledged:', data);
        showNotification(data.message, 'info');
    });

    // --- STREAMING HANDLERS ---
    socket.on('response_started', () => {
        typingIndicator.style.display = 'flex';
        addMessage('', 'bot', `bot-message-${messageIdCounter}`);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    });

    socket.on('response_chunk', (data) => {
        typingIndicator.style.display = 'none';
        const botMessage = document.getElementById(`bot-message-${messageIdCounter}`);
        if (botMessage) {
            const textElement = botMessage.querySelector('.text-content');
            textElement.innerHTML += data.text_chunk.replace(/\n/g, '<br>');
            messagesDiv.scrollTop = messagesDiv.scrollHeight;
        }

        if (data.audio_chunk_base64 && audioToggle && audioToggle.checked) {
            const audioBlob = base64toBlob(data.audio_chunk_base64, 'audio/wav');
            if (audioBlob) {
                audioQueue.push(audioBlob);
                if (!isPlayingFromQueue) {
                    playNextInQueue();
                }
            }
        }

        resetVoiceInactivityTimer(); // Reset timer on AI response
    });

    socket.on('response_finished', () => {
        typingIndicator.style.display = 'none';
        if (!isAssistantSpeaking) {
            statusDisplay.textContent = isVoiceSession ? 'Voice Session - Listening...' : 'Ready...';
        }
    });

    // --- AUDIO PLAYBACK & INTERRUPTION ---
    function playNextInQueue() {
        if (audioQueue.length === 0) {
            isPlayingFromQueue = false;
            isAssistantSpeaking = false;
            if (isConversationActive || isVoiceSession) {
                statusDisplay.textContent = isVoiceSession ? 'Voice Session - Listening...' : 'Listening...';
            }
            return;
        }

        isPlayingFromQueue = true;
        isAssistantSpeaking = true;
        statusDisplay.textContent = 'Assistant is speaking...';

        const audioBlob = audioQueue.shift();
        const audioUrl = URL.createObjectURL(audioBlob);
        audioPlayer.src = audioUrl;
        audioPlayer.play().catch(e => {
            console.error("Audio playback failed:", e);
            URL.revokeObjectURL(audioUrl);
            playNextInQueue();
        });

        audioPlayer.onended = () => {
            URL.revokeObjectURL(audioUrl);
            playNextInQueue();
        };

        audioPlayer.onerror = (e) => {
            console.error("Audio playback error:", e);
            URL.revokeObjectURL(audioUrl);
            playNextInQueue();
        };
    }
    
    function interruptAssistant() {
        if (isAssistantSpeaking) {
            console.log("INTERRUPTION: User started speaking. Halting AI playback.");
            audioPlayer.pause();
            audioPlayer.src = '';
            audioQueue = [];
            isPlayingFromQueue = false;
            isAssistantSpeaking = false;
            statusDisplay.textContent = isVoiceSession ? 'Voice Session - Listening...' : 'Listening...';
        }
    }

    // --- NEW: VOICE SESSION MANAGEMENT ---
    function startVoiceSession() {
        if (isVoiceSession) return;
        
        isVoiceSession = true;
        voiceSessionStartTime = new Date();
        console.log('Voice session started');
        
        // Update UI
        // showVoiceSessionIndicator();
        
        // Enable TTS by default for voice sessions
        if (audioToggle) {
            audioToggle.checked = true;
        }
        
        // showNotification('Voice session started. You can now have a full voice conversation!', 'success');
        resetVoiceInactivityTimer();
        
        // If not already in conversation, start it
        if (!isConversationActive) {
            startConversation();
        }
    }

    function endVoiceSession() {
        if (!isVoiceSession) return;
        
        console.log('Ending voice session explicitly');
        
        // Stop any ongoing recording
        if (isConversationActive) {
            stopConversation("voice_session_end");
        }
        
        // Emit session end event to server
        socket.emit('end_voice_session', {
            session_type: 'web_voice',
            session_duration: voiceSessionStartTime ? (new Date() - voiceSessionStartTime) / 1000 : null
        });
        
        isVoiceSession = false;
        voiceSessionStartTime = null;
        
        // Clear inactivity timer
        if (voiceInactivityTimer) {
            clearTimeout(voiceInactivityTimer);
            voiceInactivityTimer = null;
        }
        
        // Update UI
        removeVoiceSessionIndicator();
        showNotification('Voice session ended. Processing your information...', 'info');
    }

    function resetVoiceInactivityTimer() {
        if (voiceInactivityTimer) {
            clearTimeout(voiceInactivityTimer);
        }
        
        if (isVoiceSession) {
            voiceInactivityTimer = setTimeout(() => {
                console.log('Voice session timed out due to inactivity');
                endVoiceSession();
            }, VOICE_SESSION_TIMEOUT);
        }
    }

    // --- NEW: UI COMPONENTS FOR VOICE SESSION ---
    function showVoiceSessionIndicator() {
        // Remove existing indicator
        removeVoiceSessionIndicator();
        
        const indicator = document.createElement('div');
        indicator.id = 'voiceSessionIndicator';
        indicator.innerHTML = `
            <div class="voice-session-content">
                <span class="pulse-dot"></span>
                <span>Voice Session Active</span>
                <button onclick="window.endVoiceSession()" class="end-session-btn">End Session</button>
            </div>
        `;
        
        indicator.style.cssText = `
            position: fixed;
            top: 70px;
            left: 20px;
            background: #ff4757;
            color: white;
            padding: 10px 15px;
            border-radius: 25px;
            box-shadow: 0 2px 10px rgba(255,71,87,0.3);
            z-index: 999;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
        `;
        
        document.body.appendChild(indicator);
        
        // Add CSS for animations
        if (!document.getElementById('voiceSessionStyles')) {
            const style = document.createElement('style');
            style.id = 'voiceSessionStyles';
            style.textContent = `
                .pulse-dot {
                    width: 8px;
                    height: 8px;
                    background: white;
                    border-radius: 50%;
                    animation: pulse 1.5s infinite;
                }
                
                @keyframes pulse {
                    0% { opacity: 1; transform: scale(1); }
                    50% { opacity: 0.5; transform: scale(1.2); }
                    100% { opacity: 1; transform: scale(1); }
                }
                
                .end-session-btn {
                    background: rgba(255,255,255,0.2);
                    border: 1px solid rgba(255,255,255,0.3);
                    color: white;
                    padding: 5px 10px;
                    border-radius: 15px;
                    cursor: pointer;
                    font-size: 12px;
                }
                
                .end-session-btn:hover {
                    background: rgba(255,255,255,0.3);
                }
                
                .scheduling-notification {
                    animation: slideInRight 0.3s ease-out;
                }
                
                @keyframes slideInRight {
                    from {
                        transform: translateX(100%);
                        opacity: 0;
                    }
                    to {
                        transform: translateX(0);
                        opacity: 1;
                    }
                }
            `;
            document.head.appendChild(style);
        }
    }

    function removeVoiceSessionIndicator() {
        const indicator = document.getElementById('voiceSessionIndicator');
        if (indicator) {
            indicator.remove();
        }
    }

    // --- NEW: NOTIFICATION FUNCTIONS ---
    function showSchedulingNotification(data) {
        const notification = document.createElement('div');
        notification.className = 'scheduling-notification';
        notification.innerHTML = `
            <div class="notification-content">
                <h3>Appointment Scheduled!</h3>
                <p><strong>Name:</strong> ${data.details.name || 'Not specified'}</p>
                ${data.details.email ? `<p><strong>Email:</strong> ${data.details.email}</p>` : ''}
                ${data.details.phone ? `<p><strong>Phone:</strong> ${data.details.phone}</p>` : ''}
                ${data.details.purpose ? `<p><strong>Purpose:</strong> ${data.details.purpose}</p>` : ''}
                ${data.details.appointment_time ? `<p><strong>Time:</strong> ${new Date(data.details.appointment_time).toLocaleString()}</p>` : ''}
                ${data.details.calendar_link ? `<p><a href="${data.details.calendar_link}" target="_blank">Add to Calendar</a></p>` : ''}
                <p class="interaction-type">Via ${data.details.interaction_type === 'voice' ? 'Voice' : 'Text'} Chat</p>
                <button onclick="this.parentElement.parentElement.remove()" class="close-btn">Close</button>
            </div>
        `;
        
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
            z-index: 1000;
            max-width: 350px;
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 10 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 10000);
    }

    function announceSchedulingSuccess(data) {
        if ('speechSynthesis' in window) {
            const utterance = new SpeechSynthesisUtterance(
                `Great! Your appointment has been scheduled${data.details.name ? ' for ' + data.details.name : ''}. ${
                    data.details.email ? 'A confirmation email has been sent.' : ''
                } Check your calendar for details.`
            );
            utterance.rate = 0.9;
            utterance.pitch = 1;
            speechSynthesis.speak(utterance);
        }
    }

    function showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        
        const colors = {
            'info': '#3498db',
            'success': '#2ecc71', 
            'error': '#e74c3c',
            'warning': '#f39c12'
        };
        
        notification.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: ${colors[type] || colors.info};
            color: white;
            padding: 15px 20px;
            border-radius: 5px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
            z-index: 1000;
            max-width: 300px;
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            if (notification.parentElement) {
                notification.remove();
            }
        }, 5000);
    }

    // --- EXPOSE FUNCTIONS TO GLOBAL SCOPE ---
    window.endVoiceSession = endVoiceSession;

    // --- MESSAGE HANDLING ---
    function addMessage(text, sender, id = null) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message', sender === 'user' ? 'user-message' : 'bot-message');
        if (id) messageDiv.id = id;
        
        const textElement = document.createElement('div');
        textElement.className = 'text-content';
        textElement.innerHTML = text.replace(/\n/g, '<br>');
        
        messageDiv.appendChild(textElement);
        messagesDiv.appendChild(messageDiv);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }

    function addMultimodalMessage(imageUrls, text, sender, id) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message', sender === 'user' ? 'user-message' : 'bot-message');
        if (id) messageDiv.id = id;

        if (imageUrls && imageUrls.length > 0) {
            const imageContainer = document.createElement('div');
            imageContainer.classList.add('image-container');
            imageUrls.forEach(imageUrl => {
                 const imgElement = document.createElement('img');
                 imgElement.src = imageUrl;
                 imgElement.alt = "Uploaded image";
                 imageContainer.appendChild(imgElement);
            });
            messageDiv.appendChild(imageContainer);
        }

        const textElement = document.createElement('div');
        textElement.className = 'text-content';
        textElement.innerHTML = (text || '').replace(/\n/g, '<br>');
        messageDiv.appendChild(textElement);
        
        messagesDiv.appendChild(messageDiv);
        messagesDiv.scrollTop = messagesDiv.scrollHeight;
    }

    async function sendMessageToServer(messageText, audioBlob, userImageURLs) {
        messageIdCounter++;
        const images_base64_list = [];
        for (const file of uploadedImageFiles) {
            images_base64_list.push(await fileToBase64(file));
        }

        const dataToSend = {
            message: messageText,
            audio_base64: audioBlob ? await fileToBase64(audioBlob) : null,
            images_base64_list: images_base64_list,
            enable_tts: (audioToggle) ? audioToggle.checked : false
        };

        if (messageText || (userImageURLs && userImageURLs.length > 0)) {
            addMultimodalMessage(userImageURLs, messageText, 'user', `user-message-${messageIdCounter}`);
        } else if (audioBlob) {
            addMultimodalMessage(null, '...', 'user', `user-message-${messageIdCounter}`);
        }
        
        statusDisplay.textContent = 'Processing...';
        socket.emit('send_message', dataToSend);
        clearAllPreviews();
        textInput.value = '';
    }

    // --- CONVERSATION FLOW & VOICE PROCESSING ---
    if (microphoneButton) {
        microphoneButton.onclick = () => {
            if (isVoiceSession) {
                // If in voice session, clicking mic toggles conversation
                if (isConversationActive) {
                    stopConversation("user_click");
                } else {
                    startConversation();
                }
            } else {
                // If not in voice session, start voice session
                startVoiceSession();
            }
        };
    }

    async function startConversation() {
        if (isConversationActive) return;
        isConversationActive = true;
        if (microphoneButton) {
            microphoneButton.classList.add('is-listening');
        }
        clearAllPreviews();
        console.log("Conversation starting...");
        
        try {
            await calibrateAndListen();
        } catch (error) {
            console.error("Failed to start conversation:", error);
            statusDisplay.textContent = 'Could not start. Please check microphone permissions.';
            stopConversation("start_failed");
        }
    }

    function stopConversation(reason = "unknown") {
        console.log(`Stopping conversation. Reason: ${reason}`);
        if (!isConversationActive && reason !== "start_failed") return;

        isConversationActive = false;
        clearTimeout(silenceTimer);

        if (mediaRecorder && mediaRecorder.state === 'recording') {
            mediaRecorder.stop();
        }
        if (currentStream) {
            currentStream.getTracks().forEach(track => track.stop());
        }
        
        if (microphoneButton) {
            microphoneButton.classList.remove('is-listening');
        }
        
        statusDisplay.textContent = isVoiceSession ? 'Voice Session Active' : 'Conversation ended.';
    }

    async function calibrateAndListen() {
        statusDisplay.textContent = 'Calibrating... Please be silent.';
		
		const MINIMUM_THRESHOLD = 35; // Don't allow the threshold to fall below this
		const THRESHOLD_OFFSET = 25;  // A larger buffer above ambient noise
        
        const stream = await navigator.mediaDevices.getUserMedia({ 
            audio: {
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true,
                sampleRate: 16000,
                channelCount: 1
            } 
        });
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const mediaStreamSource = audioContext.createMediaStreamSource(stream);
        const analyser = audioContext.createAnalyser();
        analyser.fftSize = 2048;
        mediaStreamSource.connect(analyser);
        
        await new Promise(resolve => {
            let rmsSamples = [];
            const calibrationStartTime = Date.now();
            function runCalibration() {
                if (Date.now() - calibrationStartTime > 500) {
                    if (rmsSamples.length === 0) rmsSamples.push(10); 
                    const averageRms = rmsSamples.reduce((sum, val) => sum + val, 0) / rmsSamples.length;
                    const cappedAmbientRms = Math.min(averageRms, 35);
                    // dynamicSilenceThreshold = cappedAmbientRms + 20;
					dynamicSilenceThreshold = Math.max(MINIMUM_THRESHOLD, cappedAmbientRms + THRESHOLD_OFFSET);
                    
                    console.log(`Calibration complete. Ambient RMS: ${averageRms.toFixed(2)}, Final Threshold: ${dynamicSilenceThreshold.toFixed(2)}`);
                    resolve();
                    return;
                }
                const dataArray = new Uint8Array(analyser.frequencyBinCount);
                analyser.getByteFrequencyData(dataArray);
                const rms = Math.sqrt(dataArray.reduce((acc, val) => acc + val * val, 0) / dataArray.length);
                rmsSamples.push(rms);
                requestAnimationFrame(runCalibration);
            }
            runCalibration();
        });

        currentStream = stream;
        mediaRecorder = new MediaRecorder(currentStream, { mimeType: 'audio/webm' });
        
        audioChunks = [];
        hasSpeechStarted = false;

        mediaRecorder.onstop = () => {
            if (!isConversationActive && !isVoiceSession) return;
            const audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType });
            audioChunks = [];
            
            if (audioBlob.size > 1200 && hasSpeechStarted) {
                console.log(`Sending captured speech to server. Size: ${audioBlob.size} bytes.`);
                sendMessageToServer("", audioBlob, null);
            } else {
                console.warn(`Audio chunk discarded. Size: ${audioBlob.size} bytes.`);
            }
            
            hasSpeechStarted = false;
            
            if (isConversationActive) {
                mediaRecorder.start();
            }
        };
        
        mediaRecorder.ondataavailable = event => {
            if (event.data.size > 0) audioChunks.push(event.data);
        };
        
        mediaRecorder.start();
        statusDisplay.textContent = isVoiceSession ? 'Voice Session - Listening...' : 'Listening...';

        function processAudioFrame() {
            if (!isConversationActive) return;

            const dataArray = new Uint8Array(analyser.frequencyBinCount);
            analyser.getByteFrequencyData(dataArray);
            const rms = Math.sqrt(dataArray.reduce((acc, val) => acc + val * val, 0) / dataArray.length);

            if (rms > dynamicSilenceThreshold) {
                interruptAssistant();
                if (!hasSpeechStarted) {
                    hasSpeechStarted = true;
                    console.log("Speech detected.");
                }
                clearTimeout(silenceTimer);
                silenceTimer = null;
                resetVoiceInactivityTimer(); // Reset inactivity timer
            } else {
                if (hasSpeechStarted && !silenceTimer) {
                    silenceTimer = setTimeout(() => {
                        console.log("End of utterance detected due to silence.");
                        if (mediaRecorder.state === 'recording') {
                            mediaRecorder.stop();
                        }
                    }, 1500);
                }
            }
            requestAnimationFrame(processAudioFrame);
        }
        
        processAudioFrame();
    }

    // --- UTILITY FUNCTIONS ---
    function handleTextSubmit() {
        const message = textInput.value.trim();
        const hasImages = uploadedImageFiles.length > 0;
        if (!message && !hasImages) return;
        sendMessageToServer(message, null, uploadedImageURLs);
    }
    
    sendButton.onclick = handleTextSubmit;
    textInput.addEventListener('keypress', (e) => {
        if (e.key == "Enter" && !e.shiftKey) { e.preventDefault(); handleTextSubmit(); }
    });
    
    async function makePhoneCall() {
        const phoneNumber = phoneNumberInput.value.trim();
        if (!phoneNumber) {
            addMessage('Please provide a phone number to call.', 'bot');
            return;
        }
        if (!/^\+[1-9]\d{1,14}$/.test(phoneNumber)) {
             addMessage('Invalid phone number format. Please use E.164 format (e.g., +14155552671).', 'bot');
             return;
        }

        addMessage(`Attempting to call ${phoneNumber}...`, 'user');
        statusDisplay.textContent = `Calling ${phoneNumber}...`;

        try {
            const response = await fetch(CALL_ENDPOINT, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ phoneNumber: phoneNumber }),
            });
            const data = await response.json();
            if (response.ok) {
                addMessage(`Call initiated to ${phoneNumber}. Status: ${data.status}.`, 'bot');
            } else {
                addMessage(`Failed to start call: ${data.error || 'Unknown server error.'}`, 'bot');
            }
        } catch (error) {
            console.error('Call fetch error:', error);
            addMessage("Error: Could not connect to the server to initiate the call.", 'bot');
        } finally {
            statusDisplay.textContent = 'Ready...';
            phoneNumberInput.value = '';
        }
    }

    if (callButton) { callButton.onclick = makePhoneCall; }

    function fileToBase64(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(reader.result.split(',')[1]);
            reader.onerror = error => reject(error);
            reader.readAsDataURL(file);
        });
    }
    
    function base64toBlob(base64, mimeType) {
        if (!base64) return null;
        try {
            const byteCharacters = atob(base64);
            const byteArrays = [];
            for (let offset = 0; offset < byteCharacters.length; offset += 512) {
                const slice = byteCharacters.slice(offset, offset + 512);
                const byteNumbers = new Array(slice.length);
                for (let i = 0; i < slice.length; i++) byteNumbers[i] = slice.charCodeAt(i);
                byteArrays.push(new Uint8Array(byteNumbers));
            }
            return new Blob(byteArrays, { type: mimeType });
        } catch (e) {
            console.error("Failed to decode base64 string:", e);
            return null;
        }
    }

    if (uploadImageButton) { uploadImageButton.onclick = (e) => { e.preventDefault(); imageUploadInput.click(); } }

    imageUploadInput.onchange = (event) => {
        const newFiles = event.target.files;
        if (!newFiles.length) return;
        
        uploadedImageURLs.forEach(url => URL.revokeObjectURL(url));
        uploadedImageFiles = [];
        uploadedImageURLs = [];

        for (const file of newFiles) {
            if (file.size > 4 * 1024 * 1024) {
                alert(`File "${file.name}" exceeds the 4MB limit and will be ignored.`);
                continue;
            }
            uploadedImageFiles.push(file);
            uploadedImageURLs.push(URL.createObjectURL(file));
        }
        
        if (uploadedImageFiles.length > 0) {
            displayImagePreviews();
            statusDisplay.textContent = `${uploadedImageFiles.length} image(s) ready.`;
            textInput.focus();
        } else {
            clearAllPreviews();
            statusDisplay.textContent = 'No valid images were selected.';
        }
        imageUploadInput.value = '';
    };

    function displayImagePreviews() {
        imagePreviewArea.innerHTML = '';
        if (uploadedImageURLs.length === 0) {
            imagePreviewArea.style.display = 'none';
            return;
        }
        const previewContainer = document.createElement('div');
        previewContainer.className = 'preview-container';
        uploadedImageURLs.forEach((url, index) => {
            const wrapper = document.createElement('div');
            wrapper.className = 'preview-wrapper';
            const img = document.createElement('img');
            img.src = url;
            img.alt = `Preview ${index + 1}`;
            const removeBtn = document.createElement('button');
            removeBtn.className = 'preview-remove-button';
            removeBtn.innerHTML = '&times;';
            removeBtn.setAttribute('aria-label', `Remove image ${index + 1}`);
            removeBtn.onclick = (e) => {
                e.stopPropagation();
                URL.revokeObjectURL(uploadedImageURLs[index]);
                uploadedImageURLs.splice(index, 1);
                uploadedImageFiles.splice(index, 1);
                displayImagePreviews();
                statusDisplay.textContent = uploadedImageFiles.length > 0 
                    ? `${uploadedImageFiles.length} image(s) ready.` 
                    : 'Image(s) removed.';
            };
            wrapper.appendChild(img);
            wrapper.appendChild(removeBtn);
            previewContainer.appendChild(wrapper);
        });
        imagePreviewArea.appendChild(previewContainer);
        imagePreviewArea.style.display = 'block';
    }

    function clearAllPreviews() {
        uploadedImageURLs.forEach(url => URL.revokeObjectURL(url));
        uploadedImageFiles = [];
        uploadedImageURLs = [];
        imagePreviewArea.innerHTML = '';
        imagePreviewArea.style.display = 'none';
    }
});