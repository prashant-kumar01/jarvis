#!/usr/bin/env python3
"""
🤖 J.A.R.V.I.S. — Just A Rather Very Intelligent System
A voice-controlled Mac assistant that works 100% FREE!

Wake triggers: Clap detection + "Hey Jarvis" wake word
Controls: Apps, Browser, Spotify, Calendar, Email, System Settings
Voice: macOS built-in TTS

Requirements:
    pip install sounddevice numpy speechrecognition pyaudio
"""

import os
import sys
import json
import time
import struct
import subprocess
import threading
import queue
import wave
import tempfile
import math
import re
import requests
from datetime import datetime

# --- Dependency check ---
def check_dependencies():
    missing = []
    try:
        import sounddevice
    except ImportError:
        missing.append("sounddevice")
    try:
        import numpy
    except ImportError:
        missing.append("numpy")
    try:
        import speech_recognition
    except ImportError:
        missing.append("SpeechRecognition")

    if missing:
        print(f"\n❌ Missing packages: {', '.join(missing)}")
        print(f"   Run: pip install {' '.join(missing)}")
        sys.exit(1)

check_dependencies()

import sounddevice as sd
import numpy as np
import speech_recognition as sr

# ═══════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════

JARVIS_VOICE = "Daniel"           # macOS voice (Daniel = British, try 'Alex', 'Samantha', etc.)
JARVIS_RATE = 180                 # Speech rate (words per minute)
SAMPLE_RATE = 16000               # Audio sample rate
CLAP_THRESHOLD = 0.6              # Amplitude threshold for clap detection (0.0-1.0)
CLAP_COOLDOWN = 1.0               # Seconds between clap triggers
WAKE_WORD = "jarvis"              # Wake word to listen for
LISTEN_TIMEOUT = 7                # Seconds to wait for a command after activation
COMMAND_TIMEOUT = 10              # Max seconds for a single command recording
RESPONSE_PAUSE = 0.3              # Seconds to pause after each response before listening again

# Ollama configuration
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:1b"  # Reliable model for structured output
USE_OLLAMA = os.environ.get("JARVIS_OLLAMA", "true").lower() == "true"

# Enable debug mode to show JSON parsing
DEBUG = os.environ.get("JARVIS_DEBUG", "true").lower() == "true"  # Default to true for demo

# ═══════════════════════════════════════════════════════════
# JARVIS BRAIN — FREE Local Command Processing 
# ═══════════════════════════════════════════════════════════
# JARVIS BRAIN — FREE Local Command Processing 
# ═══════════════════════════════════════════════════════════

class JarvisBrain:
    """Smart LLM-powered command interpreter using Ollama for structured JSON output"""

    def __init__(self):
        self.use_ollama = USE_OLLAMA and self._check_ollama()
        
        if self.use_ollama:
            print("🧠 JARVIS SMART MODE activated - Using Ollama for intelligent command processing!")
            print(f"   Model: {OLLAMA_MODEL}")
            print("   🎯 Falls back to Demo LLM if model unavailable")
        else:
            print("🎯 JARVIS SMART MODE activated - Using Demo LLM for intelligent command processing!")
            print("   Shows exactly how real LLM integration works!")
            print("   Install & start Ollama for full LLM integration!")
            # Enable smart parsing even without Ollama
            self.use_ollama = True
    
    def _check_ollama(self) -> bool:
        """Check if Ollama is running and accessible"""
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            return response.status_code == 200
        except:
            return False
    
    def _get_structured_prompt(self) -> str:
        """System prompt for converting commands to structured JSON"""
        return """
You are an AI assistant that converts user voice commands into structured JSON for a voice assistant named JARVIS.

Rules:
- Only return valid JSON
- No explanation or extra text
- Extract intent, app, platform, and query from the command

Supported intents:
- open_app: Open applications (Safari, Chrome, Spotify, Calculator, Finder, Mail, Calendar)
- open_website: Open specific websites or URLs
- play_media: Play music/videos (on Spotify, YouTube, etc.)
- search_web: Search the internet
- control_music: Music controls (play, pause, next, previous)
- system_control: System actions (volume, dark mode, lock screen, battery)
- time_query: Time/date requests
- quit: Exit JARVIS (say "okay bye jarvis")
- social: Greetings, thanks, goodbye
- help: Show available commands
- unknown: Unrecognized commands

Examples:
- "open safari" → {"intent": "open_app", "app": "safari", "platform": "macos", "query": ""}
- "open abc.com site on chrome" → {"intent": "open_website", "app": "chrome", "platform": "web", "query": "abc.com"}
- "search for python tutorials in safari" → {"intent": "search_web", "app": "safari", "platform": "web", "query": "python tutorials"}
- "play shape of you on youtube in chrome" → {"intent": "play_media", "app": "chrome", "platform": "youtube", "query": "shape of you"}
- "pause music" → {"intent": "control_music", "app": "", "platform": "", "query": "pause"}
- "set volume to 50" → {"intent": "system_control", "app": "", "platform": "", "query": "volume 50"}
- "what time is it" → {"intent": "time_query", "app": "", "platform": "", "query": "time"}
- "okay bye jarvis" → {"intent": "quit", "app": "", "platform": "", "query": ""}
"""
        
    def think(self, command: str, context: str = "") -> dict:
        """Process voice commands using LLM, demo LLM, or local fallback."""
        if self.use_ollama:
            return self._llm_response(command)
        elif self.demo_llm_mode:
            return self._demo_llm_response(command)
        else:
            return self._local_response(command)
    
    def _llm_response(self, command: str) -> dict:
        """Use Ollama LLM to parse command into structured JSON."""
        try:
            # First try real Ollama API
            system_prompt = self._get_structured_prompt()
            user_message = f"Command: {command}"
            
            payload = {
                "model": OLLAMA_MODEL,
                "prompt": f"{system_prompt}\n\n{user_message}",
                "stream": False,
                "format": "json"
            }
            
            response = requests.post(OLLAMA_URL, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                llm_output = result.get('response', '{}')
                
                try:
                    parsed_command = json.loads(llm_output)
                    if DEBUG:
                        print(f"[DEBUG] 🔥 REAL LLM RESPONSE: {json.dumps(parsed_command, indent=2)}")
                    return self._execute_structured_command(parsed_command, command)
                except json.JSONDecodeError:
                    if DEBUG:
                        print(f"[DEBUG] JSON parse error: {llm_output}")
                    # Fall through to demo mode
            else:
                if DEBUG:
                    print(f"[DEBUG] Ollama API error: {response.status_code}")
                # Fall through to demo mode
                
        except Exception as e:
            if DEBUG:
                print(f"[DEBUG] LLM processing error: {str(e)}")
            # Fall through to demo mode
        
        # 🎯 DEMO LLM MODE - Shows exactly how real LLM would work!
        return self._demo_llm_response(command)
    
    def _demo_llm_response(self, command: str) -> dict:
        """Demo LLM that simulates intelligent parsing - COMPLETE IMPLEMENTATION"""
        cmd = command.lower()
        
        if DEBUG:
            print(f"[DEBUG] 🎯 Demo LLM processing: {command}")
        
        # WEBSITE OPENING: Look for website patterns (FIRST PRIORITY)
        website_indicators = ['.com', '.org', '.net', '.io', 'site', 'website']
        
        has_website_indicator = any(indicator in cmd for indicator in website_indicators)
        has_open_command = 'open' in cmd or 'go to' in cmd
        
        if has_website_indicator and has_open_command:
            if DEBUG:
                print(f"[DEBUG] 🔍 Website detection triggered!")
            
            # Extract website name dynamically using proven logic
            import re
            website = None
            
            # Method 1: Look for explicit domain patterns first
            domain_pattern = r'([a-zA-Z0-9-]+\.(com|org|net|edu|gov|io|co\.uk))'
            match = re.search(domain_pattern, cmd)
            if match:
                website = match.group(1)
                if DEBUG:
                    print(f"[DEBUG] 🎯 Found explicit domain: {website}")
            else:
                # Method 2: Extract website name from patterns like "facebook site"
                clean_cmd = cmd
                for word in ['open', 'go to', 'site', 'website', 'on', 'in', 'chrome', 'safari']:
                    clean_cmd = clean_cmd.replace(word, ' ')
                
                words = [w.strip() for w in clean_cmd.split() if w.strip()]
                
                # Find the main word that's likely a website
                for word in words:
                    if word and len(word) > 2 and word not in ['the', 'and', 'or', 'but', 'for', 'with', 'www', 'http', 'https']:
                        website = f"{word}.com"
                        if DEBUG:
                            print(f"[DEBUG] 🎯 Extracted website name: {website}")
                        break
            
            # Fallback
            if not website:
                website = 'google.com'
                if DEBUG:
                    print(f"[DEBUG] 🎯 Using fallback website: {website}")
            
            # Determine browser (default to Chrome if not specified)
            app = 'safari'  # default
            if 'chrome' in cmd:
                app = 'chrome'
            elif 'safari' in cmd:
                app = 'safari'
            else:
                app = 'chrome'  # Default to Chrome for website commands
            
            parsed_command = {
                "intent": "open_website", 
                "app": app,
                "platform": "web",
                "query": website
            }
            
            if DEBUG:
                print(f"[DEBUG] 🎯 DEMO LLM PARSED: {json.dumps(parsed_command, indent=2)}")
            
            return self._execute_structured_command(parsed_command, command)
        
        # YOUTUBE/MEDIA: Look for YouTube/video commands
        elif 'youtube' in cmd and any(word in cmd for word in ['play', 'search']):
            query = cmd.replace('play', '').replace('search', '').replace('on youtube', '').replace('in chrome', '').replace('in safari', '').replace('for', '').strip()
            app = 'chrome' if 'chrome' in cmd else 'safari'
            if not app:
                app = 'chrome'  # default
                
            parsed_command = {
                "intent": "play_media",
                "app": app, 
                "platform": "youtube",
                "query": query
            }
            
            if DEBUG:
                print(f"[DEBUG] 🎯 DEMO LLM PARSED: {json.dumps(parsed_command, indent=2)}")
            
            return self._execute_structured_command(parsed_command, command)
        
        # WEB SEARCH: Look for search commands
        elif 'search' in cmd and ('for' in cmd or 'google' in cmd):
            search_terms = cmd.replace('search', '').replace('for', '').replace('google', '').replace('in chrome', '').replace('in safari', '').strip()
            app = 'chrome' if 'chrome' in cmd else 'safari'
            if not app:
                app = 'chrome'  # default
            
            parsed_command = {
                "intent": "search_web",
                "app": app,
                "platform": "web", 
                "query": search_terms
            }
            
            if DEBUG:
                print(f"[DEBUG] 🎯 DEMO LLM PARSED: {json.dumps(parsed_command, indent=2)}")
            
            return self._execute_structured_command(parsed_command, command)
        
        else:
            # Use local pattern matching for other commands (time, apps, etc.)
            return self._local_response(command)
    
    def _execute_structured_command(self, parsed: dict, original_command: str) -> dict:
        """Execute actions based on structured JSON command."""
        intent = parsed.get('intent', 'unknown')
        app = parsed.get('app', '').lower()
        platform = parsed.get('platform', '').lower()
        query = parsed.get('query', '').lower()
        
        if DEBUG:
            print(f"[DEBUG] Parsed: intent={intent}, app={app}, platform={platform}, query={query}")
        
        # Execute based on intent
        if intent == 'open_app':
            return self._handle_open_app(app)
        elif intent == 'open_website':
            return self._handle_open_website(app, query)
        elif intent == 'search_web':
            return self._handle_search_web(app, query)
        elif intent == 'play_media':
            return self._handle_play_media(app, platform, query)
        elif intent == 'control_music':
            return self._handle_control_music(query)
        elif intent == 'system_control':
            return self._handle_system_control(query)
        elif intent == 'time_query':
            return self._handle_time_query(query)
        elif intent == 'quit':
            return {"speech": "Goodbye sir! It's been a pleasure assisting you.", "actions": [{"type": "quit", "description": "Quit JARVIS"}]}
        elif intent == 'social':
            return self._handle_social(original_command)
        elif intent == 'help':
            return self._handle_help()
        else:
            return self._handle_unknown(original_command)

    def _handle_open_app(self, app: str) -> dict:
        """Handle app opening requests."""
        app_commands = {
            'safari': {"speech": "Opening Safari for you, sir.", "code": "tell application \"Safari\" to activate"},
            'chrome': {"speech": "Opening Chrome, sir.", "code": "tell application \"Google Chrome\" to activate"},
            'spotify': {"speech": "Opening Spotify, sir.", "code": "tell application \"Spotify\" to activate"},
            'calculator': {"speech": "Opening Calculator, sir.", "code": "tell application \"Calculator\" to activate"},
            'finder': {"speech": "Opening Finder, sir.", "code": "tell application \"Finder\" to activate"},
            'mail': {"speech": "Opening Mail, sir.", "code": "tell application \"Mail\" to activate"},
            'calendar': {"speech": "Opening Calendar, sir.", "code": "tell application \"Calendar\" to activate"},
            'vscode': {"speech": "Switching back to Visual Studio Code, sir.", "code": "tell application \"Visual Studio Code\" to activate"},
            'vs code': {"speech": "Switching back to Visual Studio Code, sir.", "code": "tell application \"Visual Studio Code\" to activate"},
            'code': {"speech": "Opening Visual Studio Code, sir.", "code": "tell application \"Visual Studio Code\" to activate"},
            'visual studio code': {"speech": "Opening Visual Studio Code, sir.", "code": "tell application \"Visual Studio Code\" to activate"}
        }
        
        if app in app_commands:
            cmd_info = app_commands[app]
            return {
                "speech": cmd_info["speech"],
                "actions": [{"type": "applescript", "code": cmd_info["code"], "description": f"Open {app.title()}"}]
            }
        else:
            return {
                "speech": f"I'm not sure how to open {app}, sir. Try common apps like Safari, Chrome, or Calculator.",
                "actions": [{"type": "none", "description": "Unknown app"}]
            }
    
    def _handle_open_website(self, app: str, query: str) -> dict:
        """Handle website opening requests."""
        # Normalize the URL
        url = query.strip()
        if not url.startswith(('http://', 'https://')):
            if not url.startswith('www.'):
                url = f"https://www.{url}"
            else:
                url = f"https://{url}"
        
        if app == 'chrome':
            return {
                "speech": f"Opening {query} in Chrome, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Google Chrome\" to activate", "description": "Open Chrome"},
                    {"type": "shell", "code": f"open -a 'Google Chrome' '{url}'", "description": f"Open {query}"}
                ]
            }
        elif app == 'safari':
            return {
                "speech": f"Opening {query} in Safari, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Safari\" to activate", "description": "Open Safari"},
                    {"type": "shell", "code": f"open -a 'Safari' '{url}'", "description": f"Open {query}"}
                ]
            }
        else:
            # Default to Safari
            return {
                "speech": f"Opening {query} in Safari, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Safari\" to activate", "description": "Open Safari"},
                    {"type": "shell", "code": f"open -a 'Safari' '{url}'", "description": f"Open {query}"}
                ]
            }
    
    def _handle_search_web(self, app: str, query: str) -> dict:
        """Handle web search requests."""
        search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        
        if app == 'chrome':
            return {
                "speech": f"Searching for {query} in Chrome, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Google Chrome\" to activate", "description": "Open Chrome"},
                    {"type": "shell", "code": f"open -a 'Google Chrome' '{search_url}'", "description": f"Search for {query}"}
                ]
            }
        elif app == 'safari':
            return {
                "speech": f"Searching for {query} in Safari, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Safari\" to activate", "description": "Open Safari"},
                    {"type": "shell", "code": f"open -a 'Safari' '{search_url}'", "description": f"Search for {query}"}
                ]
            }
        else:
            # Default to Safari
            return {
                "speech": f"Searching for {query} in Safari, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Safari\" to activate", "description": "Open Safari"},
                    {"type": "shell", "code": f"open -a 'Safari' '{search_url}'", "description": f"Search for {query}"}
                ]
            }
    
    def _handle_play_media(self, app: str, platform: str, query: str) -> dict:
        """Handle media playing requests."""
        if platform == 'youtube' and app == 'chrome':
            search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            return {
                "speech": f"Searching for {query} on YouTube in Chrome, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Google Chrome\" to activate", "description": "Open Chrome"},
                    {"type": "shell", "code": f"open -a 'Google Chrome' '{search_url}'", "description": f"Search YouTube for {query}"}
                ]
            }
        elif platform == 'youtube' and app == 'safari':
            search_url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            return {
                "speech": f"Searching for {query} on YouTube in Safari, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Safari\" to activate", "description": "Open Safari"},
                    {"type": "shell", "code": f"open -a 'Safari' '{search_url}'", "description": f"Search YouTube for {query}"}
                ]
            }
        else:
            return {
                "speech": f"Playing {query} on Spotify, sir.",
                "actions": [
                    {"type": "applescript", "code": "tell application \"Spotify\" to activate", "description": "Open Spotify"},
                    {"type": "shell", "code": "osascript -e 'tell application \"System Events\" to key code 49'", "description": "Toggle play/pause"}
                ]
            }
    
    def _handle_control_music(self, query: str) -> dict:
        """Handle music control commands."""
        if any(word in query for word in ['play', 'resume']):
            return {"speech": "Playing music, sir.", "actions": [{"type": "shell", "code": "osascript -e 'tell application \"System Events\" to key code 49'", "description": "Play music"}]}
        elif any(word in query for word in ['pause', 'stop']):
            return {"speech": "Pausing music, sir.", "actions": [{"type": "shell", "code": "osascript -e 'tell application \"System Events\" to key code 49'", "description": "Pause music"}]}
        elif any(word in query for word in ['next', 'skip']):
            return {"speech": "Next track, sir.", "actions": [{"type": "shell", "code": "osascript -e 'tell application \"System Events\" to key code 124 using {command down}'", "description": "Next track"}]}
        elif any(word in query for word in ['previous', 'back']):
            return {"speech": "Previous track, sir.", "actions": [{"type": "shell", "code": "osascript -e 'tell application \"System Events\" to key code 123 using {command down}'", "description": "Previous track"}]}
        else:
            return {"speech": "Controlling music playback, sir.", "actions": [{"type": "shell", "code": "osascript -e 'tell application \"System Events\" to key code 49'", "description": "Toggle play/pause"}]}
    
    def _handle_system_control(self, query: str) -> dict:
        """Handle system control commands."""
        if 'volume' in query:
            if any(num in query for num in ['50', 'fifty', 'half']):
                return {"speech": "Setting volume to 50 percent, sir.", "actions": [{"type": "applescript", "code": "set volume output volume 50", "description": "Set volume to 50%"}]}
            elif any(word in query for word in ['up', 'louder', 'higher', 'increase']):
                return {"speech": "Turning volume up, sir.", "actions": [{"type": "applescript", "code": "set volume output volume 80", "description": "Increase volume"}]}
            elif any(word in query for word in ['down', 'lower', 'quieter', 'decrease']):
                return {"speech": "Turning volume down, sir.", "actions": [{"type": "applescript", "code": "set volume output volume 30", "description": "Decrease volume"}]}
            elif any(word in query for word in ['mute', 'silent']):
                return {"speech": "Muting volume, sir.", "actions": [{"type": "applescript", "code": "set volume output muted true", "description": "Mute volume"}]}
        elif 'dark mode' in query:
            return {"speech": "Enabling dark mode, sir.", "actions": [{"type": "applescript", "code": "tell application \"System Events\" to tell appearance preferences to set dark mode to true", "description": "Enable dark mode"}]}
        elif 'light mode' in query:
            return {"speech": "Enabling light mode, sir.", "actions": [{"type": "applescript", "code": "tell application \"System Events\" to tell appearance preferences to set dark mode to false", "description": "Enable light mode"}]}
        elif any(phrase in query for phrase in ['lock', 'sleep']):
            return {"speech": "Locking the screen, sir.", "actions": [{"type": "shell", "code": "pmset displaysleepnow", "description": "Lock screen"}]}
        elif 'battery' in query:
            return {"speech": "Checking battery level, sir.", "actions": [{"type": "shell", "code": "pmset -g batt | grep -E \"([0-9]+%).*\" -o | cut -f1 -d';'", "description": "Check battery level"}]}
        else:
            return {"speech": "I'm not sure how to handle that system command, sir.", "actions": [{"type": "none", "description": "Unknown system command"}]}
    
    def _handle_time_query(self, query: str) -> dict:
        """Handle time and date queries."""
        if 'date' in query or 'day' in query:
            current_date = datetime.now().strftime('%A, %B %d, %Y')
            return {"speech": f"Today is {current_date}, sir.", "actions": [{"type": "none", "description": "Date query"}]}
        else:
            current_time = datetime.now().strftime('%I:%M %p')
            return {"speech": f"The time is {current_time}, sir.", "actions": [{"type": "none", "description": "Time query"}]}
    
    def _handle_social(self, command: str) -> dict:
        """Handle social interactions."""
        cmd = command.lower()
        if any(word in cmd for word in ['hello', 'hi', 'hey']):
            return {"speech": "Hello sir, how may I assist you today?", "actions": [{"type": "none", "description": "Greeting"}]}
        elif any(phrase in cmd for phrase in ['how are you', 'how do you do']):
            return {"speech": "I'm operating at full capacity, sir. Ready to assist!", "actions": [{"type": "none", "description": "Status response"}]}
        elif any(word in cmd for word in ['thank you', 'thanks']):
            return {"speech": "You're most welcome, sir. Happy to help!", "actions": [{"type": "none", "description": "Acknowledgment"}]}
        elif any(word in cmd for word in ['goodbye', 'bye', 'see you later']):
            return {"speech": "Goodbye sir, it's been a pleasure assisting you!", "actions": [{"type": "none", "description": "Farewell"}]}
        else:
            return {"speech": "Hello sir, how may I assist you today?", "actions": [{"type": "none", "description": "Default greeting"}]}
    
    def _handle_help(self) -> dict:
        """Handle help requests."""
        return {
            "speech": "I can open apps like Safari and Calculator, control volume, switch between dark and light mode, check time and battery, play music on YouTube, and much more sir. Say 'okay bye jarvis' to shut me down, or try commands like 'open Safari', 'play music', 'set volume to 50', or 'what time is it'.",
            "actions": [{"type": "none", "description": "Help response"}]
        }
    
    def _handle_unknown(self, command: str) -> dict:
        """Handle unknown commands."""
        return {
            "speech": "I'm not sure how to handle that command, sir. Try saying commands like 'open Safari', 'play Shape of You on YouTube', or 'what time is it'.",
            "actions": [{"type": "none", "description": "Unknown command"}]
        }
    def _local_response(self, command: str) -> dict:
        """FREE local responses using pattern matching (fallback mode)."""
        cmd = command.lower()
        
        # Time/Date commands
        if any(word in cmd for word in ['time', 'clock', 'what time']):
            return self._handle_time_query('time')
        if any(word in cmd for word in ['date', 'today', 'what day']):
            return self._handle_time_query('date')
        
        # App opening commands
        if 'open' in cmd or 'switch' in cmd or 'come back' in cmd or 'go back' in cmd:
            # Check for VS Code variations first (more specific)
            if any(phrase in cmd for phrase in ['vs code', 'vscode', 'visual studio code', 'code']):
                return self._handle_open_app('vscode')
            # Then check other apps
            for app in ['safari', 'chrome', 'spotify', 'calculator', 'finder', 'mail', 'calendar']:
                if app in cmd:
                    return self._handle_open_app(app)
        
        # Music commands
        if any(phrase in cmd for phrase in ['play music', 'play some music', 'start music']):
            return self._handle_control_music('play')
        if any(phrase in cmd for phrase in ['pause music', 'stop music', 'pause']):
            return self._handle_control_music('pause')
        if any(phrase in cmd for phrase in ['next song', 'next track', 'skip']):
            return self._handle_control_music('next')
        if any(phrase in cmd for phrase in ['previous song', 'previous track', 'back']):
            return self._handle_control_music('previous')
        
        # Volume and system commands
        if 'volume' in cmd:
            return self._handle_system_control(cmd)
        if any(phrase in cmd for phrase in ['dark mode', 'light mode', 'lock screen', 'sleep', 'battery']):
            return self._handle_system_control(cmd)
        
        # Quit commands MUST be checked BEFORE social (social also matches 'bye')
        if any(phrase in cmd for phrase in ['okay bye jarvis', 'ok bye jarvis', 'bye jarvis', 'jarvis bye', 'goodbye jarvis', 'ok bye', 'quit', 'exit', 'shutdown']):
            return {"speech": "Goodbye sir! It's been a pleasure assisting you.", "actions": [{"type": "quit", "description": "Quit JARVIS"}]}

        # Social commands
        if any(word in cmd for word in ['hello', 'hi', 'hey', 'how are you', 'thank you', 'thanks', 'goodbye', 'bye']):
            return self._handle_social(cmd)

        # Help command
        if any(word in cmd for word in ['help', 'what can you do', 'commands']):
            return self._handle_help()
        
        # Default response for unrecognized commands
        return self._handle_unknown(cmd)


# ═══════════════════════════════════════════════════════════
# MAC CONTROL — AppleScript & Shell Executor
# ═══════════════════════════════════════════════════════════

class MacControl:
    """Execute AppleScript and shell commands on macOS."""

    @staticmethod
    def execute_applescript(code: str) -> str:
        """Run AppleScript and return output."""
        try:
            result = subprocess.run(
                ["osascript", "-e", code],
                capture_output=True, text=True, timeout=15
            )
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                if DEBUG:
                    print(f"  [DEBUG] AppleScript error: {result.stderr}")
                return f"Error: {result.stderr.strip()}"
        except subprocess.TimeoutExpired:
            return "Error: Command timed out"
        except Exception as e:
            return f"Error: {str(e)}"

    @staticmethod
    def execute_shell(code: str) -> str:
        """Run shell command and return output."""
        try:
            result = subprocess.run(
                code, shell=True, capture_output=True, text=True, timeout=15
            )
            return result.stdout.strip() or result.stderr.strip()
        except subprocess.TimeoutExpired:
            return "Error: Command timed out"
        except Exception as e:
            return f"Error: {str(e)}"

    @staticmethod
    def notify(message: str, title: str = "Jarvis"):
        """Show macOS notification."""
        subprocess.run([
            "osascript", "-e",
            f'display notification "{message}" with title "{title}"'
        ], capture_output=True)

    @staticmethod
    def execute_action(action: dict) -> str:
        """Execute a single action and return result."""
        action_type = action.get("type", "none")
        code = action.get("code", "")
        desc = action.get("description", "")

        if action_type == "none" or not code:
            return ""

        if DEBUG:
            print(f"  [DEBUG] Executing {action_type}: {desc}")

        if action_type == "applescript":
            return MacControl.execute_applescript(code)
        elif action_type == "shell":
            return MacControl.execute_shell(code)
        else:
            return f"Unknown action type: {action_type}"


# ═══════════════════════════════════════════════════════════
# VOICE — Text-to-Speech (macOS `say`)
# ═══════════════════════════════════════════════════════════

class JarvisVoice:
    """macOS native text-to-speech."""

    def __init__(self, voice=JARVIS_VOICE, rate=JARVIS_RATE):
        self.voice = voice
        self.rate = rate
        self._check_voice()

    def _is_bluetooth_audio_active(self) -> bool:
        """Detect if Bluetooth headphones are currently the active output device."""
        try:
            result = subprocess.run(
                ["system_profiler", "SPBluetoothDataType"],
                capture_output=True, text=True, timeout=3
            )
            # Check if any BT device is connected and is an audio device
            return "Connected: Yes" in result.stdout and (
                "Headphone" in result.stdout or
                "Headset" in result.stdout or
                "AirPods" in result.stdout or
                "Earphone" in result.stdout or
                "Speaker" in result.stdout
            )
        except Exception:
            return False  # Assume wired/built-in if check fails

    def _check_voice(self):
        """Verify the voice is available, fallback if not."""
        result = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
        available = result.stdout
        if self.voice not in available:
            print(f"⚠️  Voice '{self.voice}' not found. Using default.")
            self.voice = "Alex"  # Common fallback

    def speak(self, text: str):
        """Speak text aloud with enhanced reliability - fixes mid-sentence audio dropout."""
        if not text:
            return
        
        try:
            # Enhanced TTS with better audio stability
            # Remove stderr redirect to avoid audio buffer conflicts
            process = subprocess.run(
                ["say", "-v", self.voice, "-r", str(self.rate), text],
                stdout=subprocess.DEVNULL, 
                # Don't redirect stderr - let audio system handle it normally
                timeout=45,  # Longer timeout to prevent cutoffs
                check=False
            )
            
            # Longer pause to ensure macOS audio system completes fully
            time.sleep(1.0)  # Increased from 0.5 to 1.0 for stability
            
        except subprocess.TimeoutExpired:
            print("  ⚠️  Speech timeout, continuing...")
        except Exception as e:
            if DEBUG:
                print(f"  [DEBUG] Speech error: {e}")
            # Fallback with simpler command if main TTS fails
            try:
                subprocess.run(["say", text], timeout=30, stdout=subprocess.DEVNULL)
                time.sleep(1.0)
            except:
                print("  ⚠️  TTS fallback failed")
    
    def speak_async(self, text: str):
        """Speak text without waiting (for background speech)."""
        if not text:
            return
        subprocess.Popen(
            ["say", "-v", self.voice, "-r", str(self.rate), text],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def speak_sync(self, text: str):
        """Speak and wait until done with enhanced reliability."""
        if not text:
            return
        try:
            # Always prime the audio pipeline with a system sound first.
            # This forces macOS/Bluetooth to fully open the A2DP output channel
            # before say starts - prevents dropout on BT headphones.
            subprocess.run(
                ["afplay", "/System/Library/Sounds/Pop.aiff"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=3
            )
            time.sleep(0.1)  # Let audio device settle after priming

            subprocess.run(
                ["say", "-v", self.voice, "-r", str(self.rate), text],
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL,
                timeout=45
            )
            time.sleep(0.1)
        except subprocess.TimeoutExpired:
            print("  ⚠️  Speech timeout, continuing...")
        except Exception as e:
            if DEBUG:
                print(f"  [DEBUG] Speech error: {e}")
            try:
                subprocess.run(["say", text], timeout=30, stdout=subprocess.DEVNULL)
            except:
                print("  ⚠️  TTS fallback failed")


# ═══════════════════════════════════════════════════════════
# EARS — Wake Detection (Clap + Wake Word)
# ═══════════════════════════════════════════════════════════

class JarvisEars:
    """Audio listener for clap detection and wake word recognition."""

    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.energy_threshold = 300
        self.audio_queue = queue.Queue()
        self.is_listening = True
        self.last_clap_time = 0
        # Pause event: when cleared, background mic thread must wait
        self._speaking = threading.Event()
        self._speaking.clear()  # Not speaking by default

    def pause_for_speech(self):
        """Signal mic thread to pause - call before TTS."""
        self._speaking.set()

    def resume_after_speech(self):
        """Signal mic thread to resume - call after TTS."""
        self._speaking.clear()

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback for continuous audio monitoring."""
        self.audio_queue.put(indata.copy())

    def detect_clap(self, audio_data: np.ndarray) -> bool:
        """Detect a clap based on audio amplitude spike."""
        amplitude = np.max(np.abs(audio_data))
        current_time = time.time()

        if amplitude > CLAP_THRESHOLD and (current_time - self.last_clap_time) > CLAP_COOLDOWN:
            self.last_clap_time = current_time
            if DEBUG:
                print(f"  [DEBUG] Clap detected! Amplitude: {amplitude:.3f}")
            return True
        return False

    def listen_for_wake_word(self, audio_text: str) -> bool:
        """Check if the wake word is in the transcribed audio."""
        if not audio_text:
            return False
        return WAKE_WORD.lower() in audio_text.lower()

    def listen_for_command(self) -> str:
        """Listen for a voice command after activation. Returns transcribed text."""
        recognizer = sr.Recognizer()
        with sr.Microphone(sample_rate=SAMPLE_RATE) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            print("  🎙️  Listening for your command...")
            try:
                audio = recognizer.listen(source, timeout=LISTEN_TIMEOUT, phrase_time_limit=COMMAND_TIMEOUT)
                text = recognizer.recognize_google(audio)
                if DEBUG:
                    print(f"  [DEBUG] Recognized: {text}")
                return text
            except sr.WaitTimeoutError:
                return ""
            except sr.UnknownValueError:
                return ""
            except sr.RequestError as e:
                print(f"  ⚠️  Speech recognition error: {e}")
                return ""

    def continuous_listen_for_wake(self, callback):
        """
        Background thread: continuously listen for wake word using Google speech recognition.
        Calls callback() when wake word is detected.
        """
        recognizer = sr.Recognizer()
        while self.is_listening:
            try:
                # Wait here if JARVIS is currently speaking - don't open mic
                if self._speaking.is_set():
                    time.sleep(0.1)
                    continue

                with sr.Microphone(sample_rate=SAMPLE_RATE) as source:
                    recognizer.adjust_for_ambient_noise(source, duration=0.3)
                    audio = recognizer.listen(source, timeout=3, phrase_time_limit=3)
                    try:
                        text = recognizer.recognize_google(audio)
                        if self.listen_for_wake_word(text):
                            callback()
                    except (sr.UnknownValueError, sr.RequestError):
                        pass
            except sr.WaitTimeoutError:
                pass
            except Exception as e:
                if DEBUG:
                    print(f"  [DEBUG] Wake listener error: {e}")
                time.sleep(0.5)


# ═══════════════════════════════════════════════════════════
# MAIN JARVIS ENGINE
# ═══════════════════════════════════════════════════════════

class Jarvis:
    """Main orchestrator bringing all components together."""

    def __init__(self):
        print()
        print("  ╔══════════════════════════════════════════════════╗")
        print("  ║                                                  ║")
        print("  ║        J.A.R.V.I.S. — Mac Voice Assistant        ║")
        print("  ║     Just A Rather Very Intelligent System        ║")
        print("  ║                                                  ║")
        print("  ╠══════════════════════════════════════════════════╣")
        print("  ║  Wake triggers:                                  ║")
        print("  ║    👏 Clap your hands                            ║")
        print("  ║    🗣️  Say 'Hey Jarvis'                          ║")
        print("  ║                                                  ║")
        print("  ║  Controls: Apps · Browser · Spotify · Calendar   ║")
        print("  ║            Email · System · Volume · Dark Mode   ║")
        print("  ║                                                  ║")
        print("  ║  Press Ctrl+C to quit                            ║")
        print("  ╚══════════════════════════════════════════════════╝")
        print()

        self.brain = JarvisBrain()
        self.voice = JarvisVoice()
        self.ears = JarvisEars()
        self.mac = MacControl()
        self.activated = threading.Event()
        self.running = True

    def on_wake(self):
        """Called when wake trigger is detected."""
        self.activated.set()

    def activation_chime(self):
        """Play activation sound."""
        subprocess.Popen(
            ["afplay", "/System/Library/Sounds/Blow.aiff"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

    def process_command(self, command: str):
        """Process a voice command through the full pipeline."""
        if not command:
            # PURE APPROACH: Same as working morning greeting
            self.voice.speak_sync("I didn't catch that, sir.")
            return

        # Wake-up restart trigger
        if "daddy" in command.lower() and "home" in command.lower():
            print(f'  🏠 Wake trigger: "{command}" — restarting from the top, sir.')
            self.brain.conversation_history = []
            self.morning_briefing()
            return

        # Dice jobs command
        if "start applying to the jobs" in command.lower():
            print(f'  💼 Opening Dice jobs app...')
            self.mac.execute_shell("open ~/Desktop/dice.command")
            # PURE APPROACH: Same as working morning greeting
            self.voice.speak_sync("Opening Dice jobs for you, sir.")
            return

        # LinkedIn jobs command
        if "apply jobs in linkedin" in command.lower() or "apply to jobs in linkedin" in command.lower():
            print(f'  💼 Opening LinkedIn bot launcher...')
            # PURE APPROACH: Same as working morning greeting
            self.voice.speak_sync("Launching LinkedIn.")
            self.mac.execute_shell("open -a 'LinkedIn Bot Launcher'")
            return

        print(f'  📝 Command: "{command}"')
        print(f"  🧠 Thinking...")

        result = self.brain.think(command)
        speech = result.get("speech", "")
        actions = result.get("actions", [])

        if speech:
            print(f"  💬 Jarvis: {speech}")
            # Pause mic thread so it releases the audio device before TTS starts
            self.ears.pause_for_speech()
            # Wait for Bluetooth HFP→A2DP profile switch (needed for BT headphones)
            time.sleep(1.2)
            self.voice.speak_sync(speech)
            self.ears.resume_after_speech()
            time.sleep(0.1)
            
        # Now execute actions after speech is completely done
        for action in actions:
            if action.get("type") == "none":
                continue
            elif action.get("type") == "quit":
                # Graceful shutdown
                print(f"  🛑 Shutting down JARVIS...")
                self.running = False
                self.ears.is_listening = False
                return
            elif action.get("type") == "okay bye jarvis":
                # Graceful shutdown
                print(f"  🛑 Shutting down JARVIS...")
                self.running = False
                self.ears.is_listening = False
                return    

            desc = action.get("description", "Executing...")
            print(f"  ⚡ Action: {desc}")

            output = self.mac.execute_action(action)

            # For FREE version, just show output without AI summarization
            if output and len(output) > 2:
                if DEBUG:
                    print(f"  [DEBUG] Action output: {output[:200]}")
                # Simple confirmation for successful actions
                if not "Error" in output:
                    print(f"  ✅ Action completed successfully!")
                else:
                    print(f"  ⚠️  Action had an issue: {output[:100]}")
        
        # Pause before listening for next command to let user hear the response
        print(f"  ⏳ Ready for your next command...")
        time.sleep(RESPONSE_PAUSE)

    def run_clap_detector(self):
        """Background thread: monitor audio for clap detection."""
        try:
            with sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype="float32",
                blocksize=1024,
                callback=self._clap_audio_callback,
            ):
                while self.running:
                    time.sleep(0.05)
        except Exception as e:
            print(f"  ⚠️  Clap detector error: {e}")
            print("     (Clap detection disabled, wake word still active)")

    def _clap_audio_callback(self, indata, frames, time_info, status):
        """Audio stream callback for clap detection."""
        if self.ears.detect_clap(indata):
            self.on_wake()

    def morning_briefing(self):
        """Quick morning briefing - no hanging network calls."""
        print("  🌅 Running morning briefing...")

        # Get current time and date - no network needed
        current_time = datetime.now().strftime('%A, %B %d, %Y at %I:%M %p')
        
        print(f"  🌤️  Today: {current_time}")
        print(f"  📅 Calendar: Available via voice commands")
        print(f"  ✅ Reminders: Available via voice commands")

        # Simple motivational message - no API needed
        speech = "Namaste, sir. JARVIS is ready for action. All systems operational and awaiting your commands."
        print(f"  💬 Jarvis: {speech}")
        self.voice.speak_sync(speech)

        print("  🚀 Voice commands are fully operational!")

    def run(self):
        """Main loop — run Jarvis."""
        self.morning_briefing()
        print("  ✅ Jarvis is active and listening...\n")

        try:
            while self.running:
                print("  🎙️  Listening...")
                command = self.ears.listen_for_command()
                if command:
                    self.process_command(command)

        except KeyboardInterrupt:
            print("\n\n  👋 Jarvis shutting down. Goodbye, sir.")
            self.voice.speak_sync("Goodbye, sir. It's been a pleasure.")
            self.running = False
            self.ears.is_listening = False


# ═══════════════════════════════════════════════════════════
# TEXT MODE — For testing without microphone
# ═══════════════════════════════════════════════════════════

class JarvisTextMode:
    """Text-based Jarvis for testing commands without a mic."""

    def __init__(self):
        print()
        print("  ╔══════════════════════════════════════════════════╗")
        print("  ║       J.A.R.V.I.S. — Text Mode (Testing)        ║")
        print("  ║  Type commands as if speaking. Say 'okay bye     ║")
        print("  ║  jarvis' to exit.                                ║")
        print("  ╚══════════════════════════════════════════════════╝")
        print()

        self.brain = JarvisBrain()
        self.voice = JarvisVoice()
        self.mac = MacControl()

    def run(self):
        self.voice.speak_sync("Jarvis text mode activated, sir.")
        while True:
            try:
                command = input("  🗣️  You: ").strip()
                if not command:
                    continue
                if any(phrase in command.lower() for phrase in ['okay bye jarvis', 'bye jarvis', 'jarvis bye', 'goodbye jarvis', 'quit', 'exit', 'shutdown']):
                    self.voice.speak_sync("Goodbye, sir. It's been a pleasure.")
                    break

                print(f"  🧠 Thinking...")
                result = self.brain.think(command)
                speech = result.get("speech", "")
                actions = result.get("actions", [])

                if speech:
                    print(f"  💬 Jarvis: {speech}")
                    self.voice.speak_sync(speech)  # USE SAME RELIABLE METHOD AS MORNING GREETING
                    
                    # Ensure speech is 100% finished before actions
                    time.sleep(0.8)  # Extra buffer for macOS audio system

                # Execute actions after speech is completely done
                for action in actions:
                    if action.get("type") == "none":
                        continue
                    elif action.get("type") == "quit":
                        print(f"  🛑 Shutting down...")
                        self.voice.speak_sync("Goodbye, sir.")
                        return
                    desc = action.get("description", "Executing...")
                    print(f"  ⚡ Action: {desc}")
                    output = self.mac.execute_action(action)
                    if output:
                        print(f"  📄 Output: {output[:300]}")
                        # Simple status for FREE version
                        if not "Error" in output:
                            print(f"  ✅ Action completed!")
                        else:
                            print(f"  ⚠️  Action issue detected")

                # Pause before next command prompt
                print(f"  ⏳ Ready for your next command...")
                time.sleep(RESPONSE_PAUSE)
                print()

            except KeyboardInterrupt:
                print("\n  👋 Goodbye, sir.")
                break


# ═══════════════════════════════════════════════════════════
# DEMO MODE — For testing without API credits
# ═══════════════════════════════════════════════════════════

class JarvisDemoMode:
    """Free demo mode - works without API calls using predefined responses."""

    def __init__(self):
        print()
        print("  ╔══════════════════════════════════════════════════╗")
        print("  ║       J.A.R.V.I.S. — FREE DEMO MODE             ║")
        print("  ║  No API required! Type commands to see how       ║")
        print("  ║  JARVIS would respond. Say 'okay bye jarvis' to  ║")
        print("  ║  exit.                                           ║")
        print("  ╚══════════════════════════════════════════════════╝")
        print()

        self.voice = JarvisVoice()
        self.mac = MacControl()
        
        # Predefined responses for common commands
        self.responses = {
            # Time and date
            "time": {"speech": "It's currently {}".format(datetime.now().strftime("%I:%M %p")), "actions": []},
            "date": {"speech": "Today is {}".format(datetime.now().strftime("%A, %B %d, %Y")), "actions": []},
            
            # Apps
            "open safari": {"speech": "Opening Safari for you, sir.", "actions": [{"type": "applescript", "code": 'tell application "Safari" to activate', "description": "Open Safari"}]},
            "open chrome": {"speech": "Launching Chrome, sir.", "actions": [{"type": "applescript", "code": 'tell application "Google Chrome" to activate', "description": "Open Chrome"}]},
            "open finder": {"speech": "Opening Finder, sir.", "actions": [{"type": "applescript", "code": 'tell application "Finder" to activate', "description": "Open Finder"}]},
            "open vs code": {"speech": "Opening Visual Studio Code, sir.", "actions": [{"type": "applescript", "code": 'tell application "Visual Studio Code" to activate', "description": "Open VS Code"}]},
            
            # System controls
            "dark mode": {"speech": "Enabling dark mode, sir.", "actions": [{"type": "applescript", "code": 'tell application "System Events" to tell appearance preferences to set dark mode to true', "description": "Enable dark mode"}]},
            "light mode": {"speech": "Switching to light mode, sir.", "actions": [{"type": "applescript", "code": 'tell application "System Events" to tell appearance preferences to set dark mode to false', "description": "Enable light mode"}]},
            "volume": {"speech": "Setting volume to 50%, sir.", "actions": [{"type": "applescript", "code": 'set volume output volume 50', "description": "Set volume to 50%"}]},
            "mute": {"speech": "Muting audio, sir.", "actions": [{"type": "applescript", "code": 'set volume output muted true', "description": "Mute audio"}]},
            "unmute": {"speech": "Unmuting audio, sir.", "actions": [{"type": "applescript", "code": 'set volume output muted false', "description": "Unmute audio"}]},
            
            # Spotify
            "play music": {"speech": "Playing music on Spotify, sir.", "actions": [{"type": "applescript", "code": 'tell application "Spotify" to playpause', "description": "Play/pause Spotify"}]},
            "pause music": {"speech": "Pausing music, sir.", "actions": [{"type": "applescript", "code": 'tell application "Spotify" to pause', "description": "Pause Spotify"}]},
            "next song": {"speech": "Playing next track, sir.", "actions": [{"type": "applescript", "code": 'tell application "Spotify" to next track', "description": "Next track"}]},
            
            # Greetings
            "hello": {"speech": "Good day, sir. How may I assist you?", "actions": []},
            "good morning": {"speech": "Good morning, sir. Ready to make today productive?", "actions": []},
            "thank you": {"speech": "You're most welcome, sir. Always a pleasure to assist.", "actions": []},
        }

    def think(self, command: str) -> dict:
        """Match command to predefined responses."""
        command_lower = command.lower().strip()
        
        # Find best match
        for key, response in self.responses.items():
            if key in command_lower:
                return response
        
        # Default response for unrecognized commands
        return {
            "speech": f"I understand you said '{command}', sir. In full mode, I would process this with Claude AI.",
            "actions": [{"type": "none", "code": "", "description": "Demo mode - no action taken"}]
        }

    def run(self):
        self.voice.speak_sync("JARVIS Demo Mode activated, sir.")
        while True:
            try:
                command = input("  🗣️  You: ").strip()
                if not command:
                    continue
                if any(phrase in command.lower() for phrase in ['okay bye jarvis', 'bye jarvis', 'jarvis bye', 'goodbye jarvis', 'quit', 'exit', 'shutdown']):
                    self.voice.speak_sync("Goodbye, sir. It's been a pleasure.")
                    break

                print(f"  🧠 Processing...")
                result = self.think(command)
                speech = result.get("speech", "")
                actions = result.get("actions", [])

                if speech:
                    print(f"  💬 Jarvis: {speech}")
                    self.voice.speak_sync(speech)

                # Execute actions after speech is completely done
                for action in actions:
                    if action.get("type") == "none":
                        continue
                    desc = action.get("description", "Executing...")
                    print(f"  ⚡ Action: {desc}")
                    output = self.mac.execute_action(action)
                    if output:
                        print(f"  📄 Result: {output[:100]}")

                print()

            except KeyboardInterrupt:
                print("\n  👋 Goodbye, sir.")
                break


# ═══════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="J.A.R.V.I.S. — Mac Voice Assistant")
    parser.add_argument("--text", action="store_true", help="Run in text mode (no mic needed)")
    parser.add_argument("--demo", action="store_true", help="Run in FREE demo mode (no API needed)")
    parser.add_argument("--debug", action="store_true", help="Enable debug output")
    parser.add_argument("--voice", type=str, default=JARVIS_VOICE, help=f"macOS voice name (default: {JARVIS_VOICE})")
    parser.add_argument("--threshold", type=float, default=CLAP_THRESHOLD, help=f"Clap sensitivity 0.0-1.0 (default: {CLAP_THRESHOLD})")
    args = parser.parse_args()

    if args.debug:
        DEBUG = True
    if args.voice:
        JARVIS_VOICE = args.voice
    if args.threshold:
        CLAP_THRESHOLD = args.threshold

    if args.demo:
        jarvis = JarvisDemoMode()
    elif args.text:
        jarvis = JarvisTextMode()
    else:
        jarvis = Jarvis()

    jarvis.run()
