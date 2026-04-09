# J.A.R.V.I.S. — Just A Rather Very Intelligent System

> A free, local voice assistant you control with your voice. No subscriptions. No API keys. No internet required for core features.

---

## What is JARVIS?

JARVIS is a voice-controlled desktop assistant inspired by Iron Man's AI. You wake it up by clapping your hands or saying **"Hey Jarvis"**, then speak a command in plain English — it opens websites, controls apps, searches YouTube, adjusts volume, switches dark/light mode, and more.

**How it works under the hood:**

- **Demo LLM** — a built-in pattern-matching engine that understands natural language commands. Works offline, zero cost, zero setup.
- **Ollama (optional)** — if you have Ollama installed with a local AI model (like `llama3.2:1b`), JARVIS automatically upgrades to use it for smarter, more flexible understanding. Still free and local.
- **Speech Recognition** — uses Google's free speech-to-text API over the internet to convert your voice to text.
- **Text-to-Speech** — uses your OS's built-in voice engine (macOS `say` command / Windows SAPI).

**No paid API. No cloud AI. No monthly cost.**

---

## Platform Support

| Platform | Status | Notes |
|---|---|---|
| macOS | Fully supported | All features work natively |
| Windows | Partial | Needs `pyttsx3` for TTS — see Windows setup below |

---

---

## Setup on macOS

### Step 1 — Install Python 3

Check if Python is already installed:
```bash
python3 --version
```

If not, download from [python.org/downloads](https://python.org/downloads) or use Homebrew:
```bash
brew install python3
```

### Step 2 — Clone the Repository

```bash
git clone https://github.com/prashant-kumar01/jarvis.git
cd jarvis
```

### Step 3 — Install Dependencies

```bash
pip3 install sounddevice numpy SpeechRecognition pyaudio requests
```

If `pyaudio` fails, try:
```bash
brew install portaudio
pip3 install pyaudio
```

### Step 4 — Run JARVIS

```bash
python3 jarvis.py
```

That's it. No API keys. No extra config. JARVIS starts listening immediately.

**Optional — Use Ollama for smarter AI:**
```bash
# Install Ollama from https://ollama.com
ollama pull llama3.2:1b
# JARVIS auto-detects Ollama when you run it
```

---

## Setup on Windows

> **Important:** The current `jarvis.py` uses macOS-only commands (`say`, `afplay`, `osascript`, `open -a`). To run on Windows you need to install one extra package and follow the steps below.

### Step 1 — Install Python 3

1. Download Python 3.11 or 3.12 (64-bit) from [python.org/downloads](https://python.org/downloads)
2. During install, check **"Add Python to PATH"**
3. Open **Command Prompt** (Win+R → type `cmd` → Enter)
4. Verify:
   ```cmd
   python --version
   pip --version
   ```

### Step 2 — Install Git

Download from [git-scm.com/download/win](https://git-scm.com/download/win) and install with default settings.

### Step 3 — Clone the Repository

```cmd
git clone https://github.com/prashant-kumar01/jarvis.git
cd jarvis
```

### Step 4 — Install Dependencies

```cmd
pip install sounddevice numpy SpeechRecognition requests pyttsx3
```

Install `pyaudio` (often tricky on Windows):

```cmd
pip install pipwin
pipwin install pyaudio
```

If `pipwin` fails, download the correct `.whl` file for your Python version from [https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) and install it:

```cmd
pip install PyAudio‑0.2.11‑cp311‑cp311‑win_amd64.whl
```

### Step 5 — Install Microsoft Visual C++ Redistributable (if you get DLL errors)

Download from: [aka.ms/vs/17/release/vc_redist.x64.exe](https://aka.ms/vs/17/release/vc_redist.x64.exe)

### Step 6 — Run JARVIS

```cmd
python jarvis.py
```

> **Note:** On Windows, macOS-specific commands (AppleScript, `open -a`) will not execute but voice responses will still work. A full Windows-compatible version is planned.

---

## How to Use JARVIS

### Waking Up JARVIS

There are two ways to activate JARVIS after it starts:

1. **Clap your hands** — a sharp single or double clap
2. **Say "Hey Jarvis"** or just **"Jarvis"**

After activation, you'll hear a beep. Then speak your command clearly.

---

### Commands You Can Use

#### Open Websites
```
"open amazon.com"
"open github.com in chrome"
"open youtube.com in safari"
"open naukri.com"
```

#### Search the Web
```
"search for python tutorials"
"search for latest iphone price in chrome"
"google data science jobs"
```

#### YouTube
```
"play shape of you on youtube"
"play haryanvi songs on youtube in chrome"
"search relaxing music on youtube"
```

#### Open Apps
```
"open safari"
"open chrome"
"open calculator"
"open spotify"
"open vs code"
"come back to vs code"
"open finder"
"open mail"
"open calendar"
```

#### Volume & System
```
"set volume to 50"
"turn volume up"
"mute the volume"
"turn on dark mode"
"turn on light mode"
"lock the screen"
"what's my battery level"
```

#### Music Playback
```
"play music"
"pause music"
"next track"
"previous track"
```

#### Time & Date
```
"what time is it"
"what's today's date"
"what day is it"
```

#### Greetings & Conversation
```
"hello jarvis"
"how are you"
"thank you"
```

#### Quit JARVIS
```
"ok bye jarvis"
"okay bye jarvis"
"bye jarvis"
"quit"
"exit"
```

---

## Changing the Voice (macOS)

List all available voices:
```bash
say -v '?'
```

Change the voice by editing `jarvis.py` at the top:
```python
JARVIS_VOICE = "Daniel"   # British male (default)
# Other options: "Alex", "Samantha", "Karen", "Moira"
```

---

## Debug Mode

To see what JARVIS is thinking (parsed commands, JSON output):
```bash
# Debug is ON by default. To turn off, edit jarvis.py:
DEBUG = False
```

Or set via environment variable:
```bash
JARVIS_DEBUG=false python3 jarvis.py
```

---

## Optional — Ollama (Smarter AI, Still Free)

Ollama lets you run AI models locally on your machine. JARVIS auto-detects it.

```bash
# 1. Install Ollama from https://ollama.com/download
# 2. Pull a model
ollama pull llama3.2:1b

# 3. Start Ollama (runs in background)
ollama serve

# 4. Run JARVIS — it will auto-switch to Ollama mode
python3 jarvis.py
```

**Demo LLM vs Ollama:**

| Feature | Demo LLM | Ollama |
|---|---|---|
| Cost | Free | Free |
| Internet needed | No | No |
| Handles exact commands | Yes | Yes |
| Handles varied phrasing | Limited | Much better |
| Example | "open safari" works | "can you launch browser" also works |
| Setup | Zero | Install + download model (~1GB) |

---

## Project Structure

```
jarvis/
├── jarvis.py       # Main file — entire assistant is here
├── setup.sh        # Dependency installer script (macOS)
└── README.md       # This file
```

---

## Requirements

| Package | Purpose |
|---|---|
| `sounddevice` | Microphone audio capture |
| `numpy` | Audio signal processing (clap detection) |
| `SpeechRecognition` | Voice to text |
| `pyaudio` | Audio input backend |
| `requests` | Ollama API communication |
| `pyttsx3` | Text-to-speech on Windows |

---

## Troubleshooting

**Microphone not working:**
- macOS: Go to System Preferences → Security & Privacy → Microphone → allow Terminal
- Windows: Go to Settings → Privacy → Microphone → allow apps

**`pyaudio` install fails on Mac:**
```bash
brew install portaudio && pip3 install pyaudio
```

**`pyaudio` install fails on Windows:**
```cmd
pip install pipwin && pipwin install pyaudio
```

**JARVIS not hearing wake word:**
- Speak clearly and slightly louder
- Reduce background noise
- Clap instead — it's more reliable

**Clap detection too sensitive / not sensitive enough:**
Edit `jarvis.py`:
```python
CLAP_THRESHOLD = 0.6   # Lower = more sensitive, Higher = less sensitive
```

**Speech recognition needs internet:**
The `SpeechRecognition` library uses Google's free API. You need a working internet connection for voice-to-text to work.

---

## GitHub

[https://github.com/prashant-kumar01/jarvis](https://github.com/prashant-kumar01/jarvis)
python3 jarvis.py --voice "Moira"     # Irish
python3 jarvis.py --voice "Rishi"     # Indian English
```

---

## 🔧 Configuration

Edit the **CONFIGURATION** section at the top of `jarvis.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `JARVIS_VOICE` | `"Daniel"` | macOS TTS voice |
| `JARVIS_RATE` | `180` | Speech speed (words/min) |
| `CLAP_THRESHOLD` | `0.6` | Clap sensitivity (0.0–1.0) |
| `WAKE_WORD` | `"jarvis"` | Wake word trigger |
| `LISTEN_TIMEOUT` | `7` | Seconds to wait for command |

---

## 🔒 Privacy

- All voice processing uses Google Speech Recognition (free tier)
- Commands are sent to Claude API for interpretation
- No audio is stored — everything is processed in real-time
- All Mac control happens locally via AppleScript

---

## 🐛 Troubleshooting

**"Microphone not working"**
→ System Preferences → Privacy & Security → Microphone → Allow Terminal/iTerm

**"pyaudio install fails"**
```bash
brew install portaudio
pip3 install pyaudio
```

**"Clap detection too sensitive / not sensitive enough"**
→ Use `--threshold` flag or `--debug` to see amplitude values

**"Speech not recognized"**
→ Speak clearly, reduce background noise
→ Google Speech Recognition needs internet

**"AppleScript permission denied"**
→ System Preferences → Privacy & Security → Automation → Allow Terminal
→ Also check Accessibility permissions

---

## 📁 Project Structure

```
jarvis/
├── jarvis.py      # Main application (all-in-one)
├── setup.sh       # Installation script
└── README.md      # This file
```

---

## 🚀 Future Enhancements

- [ ] Picovoice Porcupine for offline wake word (no internet needed)
- [ ] ElevenLabs integration for realistic voice
- [ ] Menu bar app with status indicator
- [ ] Shortcut key trigger (e.g., double-tap Fn)
- [ ] Local Whisper for offline speech recognition
- [ ] HomeKit integration for smart home control
- [ ] Multi-monitor window management
- [ ] Custom routines ("Good morning" → open apps + read calendar + weather)

---

*"At your service, sir."* 🫡
