# Tusu AI

**Technology should adapt to people, not people struggle with technology.**

Tusu AI is a voice-first accessibility assistant that makes digital information and everyday visual or written content easier to understand. It is designed especially for blind and low-vision people, and for people who find reading difficult.

Instead of making users depend on typing, navigating complex screens, or understanding technical language, Tusu lets them interact through voice and receive clear spoken explanations. Text, camera/gallery images, and documents are also supported.

## The problem

Important information is often locked inside images, documents, small text, and complicated digital interfaces. For someone with low vision or reading difficulties, even an ordinary task—understanding a notice, reading a document, or interpreting an image—can become a barrier.

Many AI products are built mainly around typed conversations. Tusu focuses on making assistance accessible through voice, simple language, and multiple ways to provide information.

## What Tusu does

- **Voice-first interaction:** Speak naturally instead of typing every request. The interface shows voice activity states such as listening, recording, processing, responding, and speaking.
- **Image understanding:** Provide an image from the camera or gallery and ask Tusu to describe or explain its contents.
- **Document assistance:** Upload supported documents and ask for a summary, explanation, or a simpler version. Text can also be returned for reading aloud.
- **Spoken responses:** Responses can be played aloud. Users can stop playback, and speech controls are designed to cancel current and queued speech.
- **Multilingual assistance:** Supports English, Bengali, and Hindi response and voice flows.
- **Chat and history:** Sign in, continue conversations, and revisit saved chats.
- **Accessible alternatives:** Voice is central, while text interaction and visible responses remain available.

## Demo

The project includes a browser-based frontend in `frontend/index.html` and a deployed backend API at [https://tusu-project-gamma.vercel.app](https://tusu-project-gamma.vercel.app). The API root reports service status; it is not the frontend demo page. Use the frontend deployment URL configured for your hackathon submission when recording or sharing the interactive demo.

### Suggested demo flow

1. Ask Tusu a question by voice and let it respond aloud.
2. Provide an image and ask for a clear description.
3. Upload a PDF or other supported document and ask for its main points in simple language.
4. Switch the response language to Bengali or Hindi and ask a short question.
5. Show that spoken output can be stopped.

## How it is built

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | Responsive interface, voice interaction, uploads, chat and playback controls |
| Authentication | Firebase Authentication | Email/password sign-in and account creation |
| Data | Firebase Realtime Database | User chat and conversation history |
| File storage | Firebase Storage | Uploaded user files |
| Backend API | Python, FastAPI | API routes, request handling and optional Firebase token verification |
| AI inference | Cloudflare Workers AI | Text chat, spoken-chat responses, image understanding and document explanations |
| Speech services | ElevenLabs | Speech-to-text and text-to-speech |
| Browser voice | Web Speech APIs | Browser speech recognition and speech synthesis fallback where supported |

### AI model routing

Tusu uses task-specific model configuration rather than treating every request as the same task:

- Typed chat uses the configured text model.
- Voice chat uses a separate model configured for concise spoken replies.
- Image requests use a vision model with a configurable fallback chain.
- Document explanations use a document/text model after text extraction.

The default model identifiers are configured in the backend code and can be overridden with environment variables. Vision fallback is attempted when a configured vision model fails or returns an unusable response. Invalid account credentials or permissions are not fixed by switching models.

## Project structure

```text
.
├── frontend/
│   └── index.html
└── backed/
    ├── main.py
    ├── chat_ai.py
    ├── file_ai.py
    ├── voice_ai.py
    └── requirements.txt
```

The backend folder is named `backed` in the current repository.

## Run locally

### 1. Backend

Use Python 3.10+ (or a compatible Python version supported by the listed dependencies).

```bash
cd backed
python -m venv .venv
```

Activate the virtual environment, then install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the `backed` directory:

```env
CF_ACCOUNT_ID=your_cloudflare_account_id
CF_API_TOKEN=your_cloudflare_workers_ai_token

# Recommended when Firebase sign-in should be required by the API
FIREBASE_PROJECT_ID=your_firebase_project_id

# Set this to the origin serving your frontend in production
ALLOWED_ORIGINS=http://localhost:5500

# Required for ElevenLabs speech endpoints
ELEVENLABS_API_KEY=your_elevenlabs_api_key

# Optional voice configuration
ELEVENLABS_VOICE_ID=JBFqnCBsd6RMkjVDRZzb
ELEVENLABS_STT_MODEL_ID=scribe_v2
ELEVENLABS_TTS_MODEL_ID=eleven_flash_v2_5
```

Start the API:

```bash
uvicorn main:app --reload
```

The API provides a health endpoint at `/health` and interactive API documentation at `/docs`.

### 2. Frontend

Serve the `frontend` directory using a local web server (rather than opening the HTML file directly). The frontend's Firebase client configuration and API base URL are defined near the top of its JavaScript module in `frontend/index.html`. Update the API base URL when using a different backend deployment.

### 3. Firebase setup

Configure a Firebase project with:

1. **Authentication:** Enable the Email/Password provider.
2. **Realtime Database:** Create a database and apply user-scoped rules.
3. **Storage:** Create a Storage bucket and apply user-scoped access rules.
4. **Frontend configuration:** Confirm the Firebase web-app configuration in `frontend/index.html` matches your project.
5. **Backend verification:** Set `FIREBASE_PROJECT_ID` to the same project ID so the API verifies Firebase ID tokens.

Example Realtime Database rules for user-owned data (including chats):

```json
{
  "rules": {
    ".read": false,
    ".write": false,
    "users": {
      "$uid": {
        ".read": "auth != null && auth.uid === $uid",
        ".write": "auth != null && auth.uid === $uid",
        "chats": {
          ".indexOn": ["updatedAt"]
        }
      }
    }
  }
}
```

Example Firebase Storage rule for user-owned files:

```text
match /users/{uid}/{allPaths=**} {
  allow read, write: if request.auth != null && request.auth.uid == $uid;
}
```

Review and adapt Firebase rules to the exact paths used by your deployment before publishing.

## Environment variables

| Variable | Required | Purpose |
|---|---|---|
| `CF_ACCOUNT_ID` | Yes | Cloudflare account used for Workers AI |
| `CF_API_TOKEN` | Yes | Server-side Cloudflare API token with Workers AI permission |
| `FIREBASE_PROJECT_ID` | Recommended | Enables Firebase ID-token verification on the API |
| `ALLOWED_ORIGINS` | Production | Comma-separated allowed frontend origins for CORS |
| `ELEVENLABS_API_KEY` | For ElevenLabs voice endpoints | Server-side speech service credential |
| `ELEVENLABS_VOICE_ID` | No | Text-to-speech voice selection |
| `ELEVENLABS_STT_MODEL_ID` | No | Speech-to-text model selection |
| `ELEVENLABS_TTS_MODEL_ID` | No | Text-to-speech model selection |
| `TEXT_MODEL`, `VOICE_MODEL`, `VISION_MODEL`, `DOC_MODEL` | No | Override task-specific Cloudflare model defaults |
| `VISION_FALLBACK_MODELS` | No | Comma-separated vision fallback model identifiers |

Keep Cloudflare and ElevenLabs credentials in server-side environment variables. Do not commit API tokens or private keys.

## Responsible use and limitations

- Image descriptions and document explanations depend on the quality and content of the supplied input. Users should confirm important details.
- AI can make mistakes. Tusu should not be treated as a replacement for professional advice or as the sole source for safety-critical decisions.
- Microphone access requires browser permission. Voice recognition and playback behavior can vary by browser and device.
- Supported document formats and extraction quality depend on the file and the document-conversion service.
- An internet connection and correctly configured Firebase, Cloudflare, and (for ElevenLabs voice endpoints) ElevenLabs services are needed for the corresponding cloud features.

## Research and evidence

Tusu is built around an accessibility problem documented by public health and accessibility research. The sources below provide context for the problem; they are not claims that Tusu itself has been clinically evaluated or that its impact has been measured.

### Research supporting the problem

- **Vision impairment affects a large global population.** The World Health Organization reports that at least 2.2 billion people have near or distance vision impairment worldwide, and that at least 1 billion cases could have been prevented or are yet to be addressed. This highlights why access to information should not depend only on visual presentation. [WHO — Blindness and vision impairment](https://www.who.int/news-room/fact-sheets/detail/Blindness-and-visual-impairment)
- **Screen-reader users still encounter accessibility barriers.** WebAIM's 2024 Screen Reader User Survey received 1,539 valid responses. Respondents identified barriers including CAPTCHA, interactive controls that do not behave as expected, unclear links or buttons, missing keyboard accessibility, and images without appropriate descriptions. The survey is self-selected and should not be treated as representative of every screen-reader user. [WebAIM — Screen Reader User Survey #10](https://webaim.org/projects/screenreadersurvey10/)
- **Accessibility requires more than one interaction method.** W3C's Web Content Accessibility Guidelines (WCAG) 2.2 organize accessibility around content being perceivable, operable, understandable, and robust. They include guidance on text alternatives for non-text content and compatibility across devices and assistive technologies. [W3C — WCAG 2.2](https://www.w3.org/TR/WCAG22/)

### How the research connects to Tusu

| User-facing need | Tusu capability described in this project |
|---|---|
| Get information without relying only on typing | Voice-first interaction with visible text alternatives |
| Understand visual information | Image description and image-question flow |
| Access written material more easily | Document upload, text extraction, and simpler explanations |
| Hear information in a preferred language | English, Bengali, and Hindi voice/response flows |
| Control spoken output | Playback controls, including Stop |

These are product capabilities, not measured outcomes. Tusu does not claim to replace dedicated screen readers, professional accessibility tools, or human assistance.

### Product evidence

The following parts of the working product can be shown during the demo as direct evidence of the implemented experience:

1. **Voice interaction:** Start a conversation by speaking and show the listening/processing/response states.
2. **Image understanding:** Provide an image and ask Tusu to describe its contents.
3. **Document assistance:** Upload a supported document and request a plain-language explanation.
4. **Multilingual interaction:** Switch to Bengali or Hindi and ask a short question.
5. **Playback control:** Play a spoken response and use Stop to interrupt it.

The demo demonstrates the corresponding product flows. It should not be presented as a formal accessibility audit, a user study, or proof of improved outcomes for people with disabilities.

## Why Tusu matters

Accessibility should not be an extra step that users have to figure out. Tusu aims to make digital information easier to access through natural voice interaction, clear explanations, and flexible input methods.

**Technology should adapt to people, not people struggle with technology.**

---

Built for the ATLAS Hackathon: Prompt to Product.
