"""
ElderEase AI Assistant - Enhanced Version
A voice assistant with hesitation detection and decision support for elderly users
"""

import speech_recognition as sr
import pyttsx3
import datetime
import time
import json
import os
import threading
from collections import defaultdict
from pathlib import Path

# Configuration
CONFIG = {
    'speaking_rate': 150,  
    'volume': 0.9,
    'voice': 0,  
    'listen_timeout': 8,4
    
    'phrase_time_limit': 10,
    'data_file': 'elderease_data.json'
}

class ElderEaseAssistant:
    def __init__(self):
        """Initialize the voice assistant"""
        self.engine = pyttsx3.init()
        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = 0.5 # Fast response
        self.lock = threading.Lock()
        self.setup_voice()
        self.calibrate_mic()
        self.load_user_data()
        self.session_data = {
            'interactions': [],
            'hesitation_times': [],
            'decisions_made': []
        }
        
    def setup_voice(self):
        """Configure text-to-speech settings"""
        voices = self.engine.getProperty('voices')
        self.engine.setProperty('voice', voices[CONFIG['voice']].id)
        self.engine.setProperty('rate', CONFIG['speaking_rate'])
        self.engine.setProperty('volume', CONFIG['volume'])
        
    def calibrate_mic(self):
        """Calibrate microphone once at startup"""
        print("🎤 Calibrating background noise... Please wait.")
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
        print("✅ Calibration complete.")
    
    def load_user_data(self):
        """Load historical user data"""
        if os.path.exists(CONFIG['data_file']):
            with open(CONFIG['data_file'], 'r') as f:
                self.user_data = json.load(f)
        else:
            self.user_data = {
                'reminders': [],
                'medicines': [],
                'emergency_contacts': [],
                'interaction_history': [],
                'hesitation_analysis': []
            }
    
    def save_user_data(self):
        """Save user data to file"""
        with open(CONFIG['data_file'], 'w') as f:
            json.dump(self.user_data, f, indent=2)
    
    def speak(self, text, speed=None):
        """Speak text with optional speed adjustment"""
        with self.lock:
            print(f"🤖 ElderEase: {text}")
            
            try:
                # Re-initialize engine properties safely if needed usually not needed but good practice in some loops
                # But here we just use the lock
                if speed:
                    original_rate = self.engine.getProperty('rate')
                    self.engine.setProperty('rate', speed)
                    self.engine.say(text)
                    self.engine.runAndWait()
                    self.engine.setProperty('rate', original_rate)
                else:
                    self.engine.say(text)
                    self.engine.runAndWait()
            except Exception as e:
                print(f"TTS Error: {e}")
    
    def listen(self, detect_hesitation=False):
        """
        Listen for voice input with optional hesitation detection
        Returns: (command, hesitation_time)
        """
        with self.lock:
            with sr.Microphone() as source:
                print("🎤 Listening...")
                # Ambient noise is already adjusted in __init__
                
                start_time = time.time()
                speech_detected = False
                
                try:
                    audio = self.recognizer.listen(
                        source,
                        timeout=CONFIG['listen_timeout'],
                        phrase_time_limit=CONFIG['phrase_time_limit']
                    )
                    speech_detected = True
                    hesitation_time = time.time() - start_time
                    
                except sr.WaitTimeoutError:
                    hesitation_time = CONFIG['listen_timeout']
                    # Don't speak here to avoid spamming "I didn't hear anything" in background loop
                    # self.speak("I didn't hear anything. Would you like me to repeat?", speed=140)
                    return "", hesitation_time
        
        if not speech_detected:
            return "", 0
        
        # Try to recognize speech
        try:
            command = self.recognizer.recognize_google(audio)
            print(f"🧑 You said: {command}")
            
            # Log hesitation if enabled
            if detect_hesitation:
                self.session_data['hesitation_times'].append({
                    'command': command,
                    'time': hesitation_time,
                    'timestamp': datetime.datetime.now().isoformat()
                })
            
            return command.lower(), hesitation_time
            
        except sr.UnknownValueError:
            self.speak("Sorry, I couldn't understand. Please speak clearly.", speed=140)
            return "", hesitation_time
        except sr.RequestError as e:
            print(f"⚠️ API Error: {e}")
            self.speak("I'm having trouble with my connection. Please try again.")
            return "", hesitation_time
        except Exception as e:
            print(f"⚠️ Error: {e}")
            self.speak("Something went wrong. Please try again.")
            return "", hesitation_time
    
    def tell_time(self):
        """Tell current time in elder-friendly format"""
        now = datetime.datetime.now()
        time_str = now.strftime("%I:%M %p")
        # Remove leading zero for single-digit hours
        time_str = time_str.lstrip("0")
        
        self.speak(f"The time is {time_str}")
        
        # Add contextual information
        hour = now.hour
        if 5 <= hour < 12:
            self.speak("Good morning!")
        elif 12 <= hour < 17:
            self.speak("Good afternoon!")
        elif 17 <= hour < 21:
            self.speak("Good evening!")
        else:
            self.speak("It's night time. Don't forget to rest well.")
    
    def tell_date(self):
        """Tell current date with day of week"""
        today = datetime.date.today()
        day_name = today.strftime("%A")
        date_str = today.strftime("%B %d, %Y")
        
        self.speak(f"Today is {day_name}, {date_str}")
    
    def set_reminder(self):
        """Set a reminder with medicine support"""
        self.speak("What should I remind you about?")
        reminder_text, _ = self.listen()
        
        if not reminder_text:
            return
        
        self.speak("In how many minutes should I remind you?")
        mins_text, hesitation = self.listen(detect_hesitation=True)
        
        # Detect hesitation in decision-making
        if hesitation > 5:
            self.speak("Take your time. There's no rush.", speed=140)
        
        # Try to extract number
        minutes = self.extract_number(mins_text)
        
        if minutes:
            self.speak(f"Okay, I'll remind you about {reminder_text} in {minutes} minutes.")
            
            # Save reminder
            reminder = {
                'text': reminder_text,
                'minutes': minutes,
                'set_at': datetime.datetime.now().isoformat(),
                'reminded': False
            }
            self.user_data['reminders'].append(reminder)
            self.save_user_data()
            
            # Wait and remind
            time.sleep(minutes * 60)
            self.speak(f"Reminder: {reminder_text}")
            
            # Mark as reminded
            reminder['reminded'] = True
            self.save_user_data()
        else:
            self.speak("Sorry, I couldn't understand the number. Let's try again.")
    
    def extract_number(self, text):
        """Extract number from text"""
        # Handle direct numbers
        words_to_numbers = {
            'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
            'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
            'fifteen': 15, 'twenty': 20, 'thirty': 30, 'forty': 40,
            'fifty': 50, 'sixty': 60
        }
        
        # Try to find digit
        words = text.split()
        for word in words:
            if word.isdigit():
                return int(word)
            if word in words_to_numbers:
                return words_to_numbers[word]
        
        return None
    
    def add_medicine(self):
        """Add medicine to schedule"""
        self.speak("What medicine do you want to add?")
        medicine_name, _ = self.listen()
        
        if not medicine_name:
            return
        
        self.speak("How many times per day?")
        times_text, _ = self.listen()
        times = self.extract_number(times_text)
        
        if times:
            medicine = {
                'name': medicine_name,
                'times_per_day': times,
                'added_at': datetime.datetime.now().isoformat()
            }
            self.user_data['medicines'].append(medicine)
            self.save_user_data()
            self.speak(f"Added {medicine_name}, {times} times per day.")  
        else:
            self.speak("Sorry, I didn't get that. Let's try again.")
    
    def emergency_help(self):
        """Provide emergency assistance"""
        self.speak("Emergency detected. Are you okay? Say yes or no.", speed=130)
        response, _ = self.listen()
        
        if 'yes' in response or 'ok' in response or 'fine' in response:
            self.speak("Glad you're okay. I'm here if you need anything.")
        else:
            self.speak("I'm notifying your emergency contacts.", speed=130)
            
            if self.user_data['emergency_contacts']:
                for contact in self.user_data['emergency_contacts']:
                    self.speak(f"Calling {contact['name']}")
                    # In real implementation: trigger phone call
            else:
                self.speak("No emergency contacts set up. Please add them in settings.")
    
    def decision_assistance(self):
        """Help with making decisions (hesitation detection)"""
        self.speak("I can help you make a decision. What are you deciding between?")
        self.speak("Tell me option A")
        
        option_a, hesitation_a = self.listen(detect_hesitation=True)
        if not option_a:
            return
        
        self.speak("And tell me option B")
        option_b, hesitation_b = self.listen(detect_hesitation=True)
        if not option_b:
            return
        
        self.speak("Now, which one feels right to you?")
        choice, decision_time = self.listen(detect_hesitation=True)
        
        # Analyze decision
        decision_data = {
            'option_a': option_a,
            'option_b': option_b,
            'choice': choice,
            'hesitation_a': hesitation_a,
            'hesitation_b': hesitation_b,
            'decision_time': decision_time,
            'timestamp': datetime.datetime.now().isoformat()
        }
        
        self.session_data['decisions_made'].append(decision_data)
        self.user_data['hesitation_analysis'].append(decision_data)
        self.save_user_data()
        
        # Provide feedback
        if decision_time > 7:
            self.speak("You took your time thinking about this. That shows you care about making the right choice.")
        else:
            self.speak("You decided quickly. You seem confident about this.")
        
        # Confirm choice
        if 'a' in choice or option_a.lower() in choice:
            self.speak(f"You chose {option_a}. I hope it works out well for you!")
        elif 'b' in choice or option_b.lower() in choice:
            self.speak(f"You chose {option_b}. I hope it works out well for you!")
        else:
            self.speak("Whatever you decide, I'm here to support you.")
    
    def show_statistics(self):
        """Show usage statistics"""
        total_interactions = len(self.user_data['interaction_history'])
        total_decisions = len(self.user_data['hesitation_analysis'])
        
        if total_decisions > 0:
            avg_hesitation = sum(d['decision_time'] for d in self.user_data['hesitation_analysis']) / total_decisions
            self.speak(f"You've made {total_decisions} decisions with me.")
            self.speak(f"On average, you take {avg_hesitation:.1f} seconds to decide.")
        
        if self.user_data['medicines']:
            self.speak(f"You have {len(self.user_data['medicines'])} medicines in your schedule.")
    
    def help_menu(self):
        """Show available commands"""
        self.speak("Here's what I can do for you:", speed=140)
        commands = [
            "Tell time or date",
            "Set reminders",
            "Manage medicines",
            "Help with decisions",
            "Emergency assistance",
            "Show statistics"
        ]
        
        for i, cmd in enumerate(commands, 1):
            self.speak(f"{i}. {cmd}", speed=150)
    
    def process_command(self, command):
        """
        Process a command string and return True to continue, False to exit.
        """
        if command == "":
            return True

        # Log interaction
        self.user_data['interaction_history'].append({
            'command': command,
            'timestamp': datetime.datetime.now().isoformat()
        })
        
        # Process commands
        if any(word in command for word in ['time', 'clock']):
            self.tell_time()
        
        elif any(word in command for word in ['date', 'day', 'today']):
            self.tell_date()
        
        elif any(word in command for word in ['remind', 'reminder']):
            self.set_reminder()
        
        elif any(word in command for word in ['medicine', 'medication', 'pill']):
            self.add_medicine()
        
        elif any(word in command for word in ['decide', 'decision', 'choose', 'help me choose']):
            self.decision_assistance()
        
        elif any(word in command for word in ['emergency', 'help', 'urgent']):
            self.emergency_help()
        
        elif any(word in command for word in ['statistics', 'stats', 'how am i doing']):
            self.show_statistics()
        
        elif any(word in command for word in ['help', 'what can you do', 'commands']):
            self.help_menu()
        
        elif any(word in command for word in ['stop', 'exit', 'bye', 'goodbye', 'quit']):
            self.speak("Goodbye! Take care of yourself. I'm always here when you need me.")
            self.save_user_data()
            return False
            
        else:
            self.speak("I'm not sure I understood that. Say 'help' to hear what I can do.")
            
        return True

    def run(self):
        """Main loop"""
        self.speak("Hello, I am ElderEase, your personal assistant.")
        self.speak("I can help you with time, reminders, medicines, and decisions.")
        
        running = True
        while running:
            command, _ = self.listen()
            running = self.process_command(command)

if __name__ == "__main__":
    try:
        assistant = ElderEaseAssistant()
        assistant.run()
    except KeyboardInterrupt:
        print("\n\n👋 ElderEase shutting down gracefully...")
    except Exception as e:
        print(f"⚠️ Critical Error: {e}")
