// Configuration
const CONFIG = {
    speakingRate: 0.9, // Slightly slower for elderly
    pitch: 1,
    volume: 1,
    voiceIndex: 0 // Default voice
};

// State
let state = {
    isListening: false,
    hesitationData: [],
    lastPromptTime: 0,
    waitingFor: null, // 'reminder_time', 'medicine_name', 'decision_a', 'decision_b', 'decision_choice'
    tempData: {}
};

// DOM Elements
const micButton = document.getElementById('micButton');
const statusText = document.getElementById('statusText');
const conversationArea = document.getElementById('conversationArea');
const connectionStatus = document.getElementById('connectionStatus');
const visualizer = document.getElementById('visualizer');

// Speech Recognition Setup
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition;

if (SpeechRecognition) {
    recognition = new SpeechRecognition();
    recognition.continuous = false; // We want turn-taking
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => {
        state.isListening = true;
        micButton.classList.add('listening');
        visualizer.classList.add('active');
        statusText.textContent = "Listening...";
    };

    recognition.onend = () => {
        state.isListening = false;
        micButton.classList.remove('listening');
        visualizer.classList.remove('active');
        statusText.textContent = "Tap microphone to speak";
    };

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        addMessage(transcript, 'user');
        processCommand(transcript.toLowerCase());
    };

    recognition.onerror = (event) => {
        console.error("Speech recognition error", event.error);
        statusText.textContent = "Error. Please try again.";
        speak("I didn't catch that. Please try again.");
    };
} else {
    statusText.textContent = "Browser not supported";
    alert("Speech Recognition API not supported in this browser. Please use Chrome, Edge, or Safari.");
}

// Speech Synthesis Setup
const synth = window.speechSynthesis;
let voices = [];

function loadVoices() {
    voices = synth.getVoices();
}

if (speechSynthesis.onvoiceschanged !== undefined) {
    speechSynthesis.onvoiceschanged = loadVoices;
}

function speak(text, callback) {
    if (synth.speaking) {
        console.error('speechSynthesis.speaking');
        return;
    }

    if (text !== '') {
        const utterThis = new SpeechSynthesisUtterance(text);

        // Try to find a good female voice (often clearer) or use default
        const preferredVoice = voices.find(v => v.name.includes('Google US English') || v.name.includes('Samantha'));
        if (preferredVoice) {
            utterThis.voice = preferredVoice;
        }

        utterThis.pitch = CONFIG.pitch;
        utterThis.rate = CONFIG.speakingRate;
        utterThis.volume = CONFIG.volume;

        utterThis.onend = function (event) {
            if (callback) callback();
        };

        utterThis.onerror = function (event) {
            console.error('SpeechSynthesisUtterance.onerror');
        };

        addMessage(text, 'bot');
        synth.speak(utterThis);
    }
}

// UI Functions
function addMessage(text, sender) {
    const messageDiv = document.createElement('div');
    messageDiv.classList.add('message', sender);
    messageDiv.textContent = text;
    conversationArea.appendChild(messageDiv);

    // Auto scroll to bottom
    conversationArea.scrollTop = conversationArea.scrollHeight;
}

// Core Logic
function processCommand(command) {
    const now = Date.now();

    // Hesitation Detection (Simple version: time since last prompt to now is not fully accurate without continuous listening, 
    // but we can measure time-to-respond if we were waiting for an answer)
    let hesitationTime = 0;
    if (state.lastPromptTime > 0) {
        hesitationTime = (now - state.lastPromptTime) / 1000;
        state.lastPromptTime = 0; // Reset
    }

    // Handle ongoing flows
    if (state.waitingFor) {
        handleFlow(command, hesitationTime);
        return;
    }

    // General Commands
    if (command.includes('time') || command.includes('clock')) {
        tellTime();
    } else if (command.includes('date') || command.includes('day') || command.includes('today')) {
        tellDate();
    } else if (command.includes('remind') || command.includes('reminder')) {
        startReminderFlow();
    } else if (command.includes('medicine') || command.includes('medication') || command.includes('pill')) {
        startMedicineFlow();
    } else if (command.includes('decide') || command.includes('decision') || command.includes('choose')) {
        startDecisionFlow();
    } else if (command.includes('emergency') || command.includes('help') || command.includes('urgent')) {
        emergencyHelp();
    } else if (command.includes('stats') || command.includes('statistics')) {
        showStats();
    } else if (command.includes('stop') || command.includes('exit') || command.includes('bye')) {
        speak("Goodbye! Take care.", () => {
            // Optional: Close window or reset
        });
    } else {
        speak("I'm not sure I understood. You can ask for time, date, reminders, or help with decisions.");
    }
}

// Feature Implementations
function tellTime() {
    const now = new Date();
    let hours = now.getHours();
    const minutes = now.getMinutes();
    const ampm = hours >= 12 ? 'PM' : 'AM';

    hours = hours % 12;
    hours = hours ? hours : 12;

    const timeString = `${hours}:${minutes < 10 ? '0' + minutes : minutes} ${ampm}`;

    let greeting = "";
    const h = now.getHours();
    if (h >= 5 && h < 12) greeting = "Good morning!";
    else if (h >= 12 && h < 17) greeting = "Good afternoon!";
    else if (h >= 17 && h < 21) greeting = "Good evening!";
    else greeting = "It's getting late.";

    speak(`${greeting} The time is ${timeString}`);
}

function tellDate() {
    const now = new Date();
    const options = { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' };
    const dateString = now.toLocaleDateString('en-US', options);
    speak(`Today is ${dateString}`);
}

// Reminder Flow
function startReminderFlow() {
    state.waitingFor = 'reminder_text';
    speak("What should I remind you about?");
    state.lastPromptTime = Date.now();
    startListeningDelayed();
}

// Medicine Flow
function startMedicineFlow() {
    state.waitingFor = 'medicine_name';
    speak("What medicine do you want to add?");
    state.lastPromptTime = Date.now();
    startListeningDelayed();
}

// Decision Flow
function startDecisionFlow() {
    state.waitingFor = 'decision_a';
    speak("I can help. Tell me option A.");
    state.lastPromptTime = Date.now();
    startListeningDelayed();
}

function handleFlow(command, hesitationTime) {
    // Decision Flow Logic
    if (state.waitingFor === 'decision_a') {
        state.tempData.optionA = command;
        state.tempData.hesitationA = hesitationTime;

        state.waitingFor = 'decision_b';
        speak("Okay. And tell me option B.");
        state.lastPromptTime = Date.now();
        startListeningDelayed();
        return;
    }

    if (state.waitingFor === 'decision_b') {
        state.tempData.optionB = command;
        state.tempData.hesitationB = hesitationTime;

        state.waitingFor = 'decision_choice';
        speak(`Now, thinking about ${state.tempData.optionA} and ${state.tempData.optionB}, which one feels right?`);
        state.lastPromptTime = Date.now();
        startListeningDelayed();
        return;
    }

    if (state.waitingFor === 'decision_choice') {
        const choice = command;
        const decisionTime = hesitationTime;

        // Analyze
        let feedback = "";
        if (decisionTime > 5) {
            feedback = "You took your time thinking. That shows you care about this choice.";
        } else {
            feedback = "You decided quickly. You seem confident.";
        }

        speak(`${feedback} I hope ${choice} works out perfectly for you.`);

        // Reset
        state.waitingFor = null;
        state.tempData = {};

        // Save stat
        saveStat({ type: 'decision', time: decisionTime, timestamp: new Date().toISOString() });
        return;
    }

    // Reminder Flow Logic
    if (state.waitingFor === 'reminder_text') {
        state.tempData.reminderText = command;
        state.waitingFor = 'reminder_time';
        speak("In how many minutes?");
        startListeningDelayed();
        return;
    }

    if (state.waitingFor === 'reminder_time') {
        const minutes = extractNumber(command);
        if (minutes) {
            const reminderText = state.tempData.reminderText; // Capture variable for closure
            const reminderTimeMs = minutes * 60 * 1000;

            speak(`Okay, I'll remind you to ${reminderText} in ${minutes} minutes.`);

            setTimeout(() => {
                const alertText = `Reminder: ${reminderText}`;
                speak(alertText);
                alert(alertText);
            }, reminderTimeMs);

            state.waitingFor = null;
            state.tempData = {};
        } else {
            speak("I didn't hear a number. Please say how many minutes.");
            startListeningDelayed();
        }
        return;
    }

    // Medicine Flow Logic
    if (state.waitingFor === 'medicine_name') {
        state.tempData.medName = command;
        state.waitingFor = 'medicine_times';
        speak("How many times a day?");
        startListeningDelayed();
        return;
    }

    if (state.waitingFor === 'medicine_times') {
        const times = extractNumber(command);
        if (times) {
            speak(`Added ${state.tempData.medName}, ${times} times a day.`);
            // Save to local storage (mock)
            const meds = JSON.parse(localStorage.getItem('medicines') || '[]');
            meds.push({ name: state.tempData.medName, times: times });
            localStorage.setItem('medicines', JSON.stringify(meds));

            state.waitingFor = null;
            state.tempData = {};
        } else {
            speak("Please say a number.");
            startListeningDelayed();
        }
        return;
    }
}

// Check for File Protocol
if (window.location.protocol === 'file:') {
    const warning = document.createElement('div');
    warning.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        background: #ef4444;
        color: white;
        text-align: center;
        padding: 1rem;
        z-index: 1000;
        font-weight: bold;
    `;
    warning.innerHTML = `
        ⚠️ You are running this file directly. Microphone permissions will not be saved. <br>
        Please run <code>run_elderease.py</code> to fix the permission issue.
    `;
    document.body.prepend(warning);
}

function emergencyHelp() {
    speak("Emergency detected. I am alerting your contacts.");
    // Simulation
    addMessage("🚨 Calling Emergency Contacts...", 'bot');
    setTimeout(() => {
        speak("I have notified them. Stay calm, help is coming.");
    }, 2000);
}

function showStats() {
    const history = JSON.parse(localStorage.getItem('decisionStats') || '[]');
    const count = history.length;
    speak(`You have asked for my help with decisions ${count} times.`);
}

// Helpers
function extractNumber(text) {
    const words = {
        'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
        'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
        'fifteen': 15, 'twenty': 20, 'thirty': 30
    };

    // Check digits
    const digitMatch = text.match(/\d+/);
    if (digitMatch) return parseInt(digitMatch[0]);

    // Check words
    for (let word of text.split(' ')) {
        if (words[word]) return words[word];
    }
    return null;
}

function saveStat(data) {
    const stats = JSON.parse(localStorage.getItem('decisionStats') || '[]');
    stats.push(data);
    localStorage.setItem('decisionStats', JSON.stringify(stats));
}

function startListeningDelayed() {
    // Wait for synth to likely finish (imperfect but simple)
    // or just rely on user tapping the button again for web limitations on auto-mic
    // Modern browsers block auto-mic start without user interaction.
    // We will ask user to tap.
    // However, if we want "conversational", we can try starting it if the user just clicked recently.
    // For now, let's just update prompt text.
    statusText.textContent = "Tap mic to reply";

    // Attempt auto-start if allowed (often fails without fresh click)
    try {
        setTimeout(() => {
            if (!state.isListening && !synth.speaking) {
                recognition.start();
            }
        }, 1000);
    } catch (e) {
        console.log("Auto-start mic failed, waiting for user click");
    }
}

// Event Listeners
micButton.addEventListener('click', () => {
    if (state.isListening) {
        recognition.stop();
    } else {
        recognition.start();
    }
});
