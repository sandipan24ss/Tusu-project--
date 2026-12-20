# Tusu AI

**Technology should adapt to people, not people struggle with technology.**

Tusu AI is a voice-first, multimodal assistant designed to make visual and written information easier to access and understand, particularly for blind and low-vision people and people who find reading difficult. Users can speak, type, provide an image, or upload a supported document, then receive a clear response that can also be spoken aloud.

## The problem

Everyday information is often presented visually or buried in documents: notices, forms, screenshots, labels, and other written content. This can create barriers for people who cannot easily read small text, interpret an image, or navigate a typing-heavy interface.

Many AI assistants are designed mainly around typed chat. Tusu brings voice, image understanding, document assistance, and multilingual responses into one workflow. It is an assistive information tool, not a replacement for a dedicated screen reader or other specialist accessibility technology.

## What Tusu does

- **Voice-first interaction:** Speak instead of typing every request. The interface communicates listening, processing, response, and speaking states.
- **Image understanding:** Use a camera image or choose an image from the gallery, then ask for a description or explanation.
- **Document assistance:** Upload PDF, TXT, or DOCX files to extract text, read it aloud, or ask for a simpler explanation.
- **Spoken responses:** Listen to answers and stop playback. Speech controls are intended to cancel active and queued speech.
- **Multilingual assistance:** English, Bengali, and Hindi are supported in the voice and response flows.
- **Conversation history:** Sign in, continue conversations, and revisit saved chats.
- **Flexible interaction:** Voice is central, while typing and visible text responses remain available.

## Try the prototype

- **[Open the frontend preview](https://tusu-project-frontend-git-docs-atlas-r-60c0cf-sandipanr823-8558.vercel.app)**
- **[Backend API status](https://tusu-project-gamma.vercel.app/health)** · The API is not the user-facing frontend.

The frontend link above is a Vercel preview deployment. Confirm that the public prototype URL included in the final hackathon submission is accessible to judges.

### Suggested demo flow

1. Ask Tusu a question by voice and show the listening and response states.
2. Provide an image and ask Tusu to describe it.
3. Upload a PDF, TXT, or DOCX file and request a plain-language explanation.
4. Switch to Bengali or Hindi and ask a short question.
5. Play a spoken response and demonstrate the Stop control.

## AI and technical approach

Tusu uses different model configurations for different tasks instead of sending every request through one model.

| Task | Technology / default model | What it does |
|---|---|---|
| Typed chat | Cloudflare Workers AI · `@cf/openai/gpt-oss-120b` | Streams conversational responses |
| Spoken-chat response | Cloudflare Workers AI · `@cf/zai-org/glm-4.7-flash` | Generates shorter responses for speech |
| Image understanding | Cloudflare Workers AI · `@cf/meta/llama-3.2-11b-vision-instruct` | Interprets image input |
| Vision fallback | `@cf/qwen/qwen3.8-27b`, then `@cf/meta/llama-4-scout-17b-16e-instruct` | Tries alternate vision models if the primary model fails or returns an unusable answer |
| Document conversion | Cloudflare Workers AI `/tomarkdown` | Extracts document content before explanation |
| Document explanation | Cloudflare Workers AI · `@cf/openai/gpt-oss-120b` | Answers questions about extracted text |
| Speech-to-text and text-to-speech | ElevenLabs | Handles server-side speech recognition and generated audio |
| Browser speech fallback | Web Speech APIs | Provides browser-based speech support where available |

Model identifiers can be overridden through environment variables. The vision fallback chain does not fix invalid Cloudflare credentials or missing account permissions.

### System architecture

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | HTML, CSS, JavaScript | Responsive interface, voice interaction, image/document uploads, chat, and playback controls |
| Authentication | Firebase Authentication | Email/password sign-in and account creation |
| Data | Firebase Realtime Database | User chat and conversation history |
| File storage | Firebase Storage | Uploaded user files |
| Backend API | Python, FastAPI | API routes, request handling, and optional Firebase ID-token verification |
| AI inference | Cloudflare Workers AI | Chat, voice-chat responses, image understanding, and document explanations |
| Speech services | ElevenLabs | Speech-to-text and text-to-speech |
| Browser voice | Web Speech APIs | Browser speech recognition and speech synthesis fallback where supported |

## Research and evidence

The following sources establish the wider accessibility problem and relevant standards. They are not evidence that Tusu has been clinically evaluated or that it has produced measured improvements.

- **World Health Organization:** At least 2.2 billion people have near or distance vision impairment worldwide; at least 1 billion cases could have been prevented or are yet to be addressed. [WHO — Blindness and vision impairment](https://www.who.int/news-room/fact-sheets/detail/Blindness-and-visual-impairment)
- **WebAIM Screen Reader User Survey #10 (2024):** The survey received 1,539 valid responses and reports recurring barriers involving CAPTCHA, interactive controls, unclear links and buttons, keyboard accessibility, and images without suitable descriptions. It is a self-selected survey, not a representative sample of every screen-reader user. [WebAIM — Screen Reader User Survey #10](https://webaim.org/projects/screenreadersurvey10/)
- **W3C WCAG 2.2:** The guidelines organize accessibility around content being perceivable, operable, understandable, and robust, including text alternatives for non-text content and compatibility with assistive technologies. [W3C — WCAG 2.2](https://www.w3.org/TR/WCAG22/)

### How the research connects to the product

| Identified need | Related Tusu capability |
|---|---|
| Access information without relying only on typing | Voice interaction and visible text responses |
| Understand visual information | Image description and image-question flow |
| Access written material more easily | Document text extraction, reading, and explanation |
| Receive spoken information in a preferred language | English, Bengali, and Hindi flows |
| Control spoken output | Playback controls, including Stop |

### Demonstrable product evidence

The prototype can be used to demonstrate the corresponding flows: voice interaction, image understanding, document assistance, Bengali/Hindi responses, and stopping spoken output. These are demonstrations of product functionality, not a formal accessibility audit, controlled user study, or proof of improved outcomes. Do not present them as such.

## Responsible use and limitations

- Image descriptions and document explanations depend on the quality and content of the supplied input. Important details should be confirmed.
- AI can make mistakes. Tusu should not be the sole source for safety-critical decisions.
- Microphone access requires browser permission. Voice recognition and playback can vary by browser and device.
- Document extraction depends on the supported file format and conversion service. The current frontend accepts PDF, TXT, and DOCX files.
- An internet connection and correctly configured Firebase, Cloudflare, and (for ElevenLabs speech endpoints) ElevenLabs services are required for the corresponding cloud features.
- The backend only enforces Firebase ID-token verification when `FIREBASE_PROJECT_ID` is configured. Configure it for deployments that require signed-in API access.
- Configure `ALLOWED_ORIGINS` to the intended frontend origin(s) in production. The backend code otherwise defaults to allowing all origins.

## Run locally

### 1. Backend

Use Python 3.10+ (or a compatible Python version supported by the dependencies).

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

# Set to enforce Firebase ID-token verification on the API
FIREBASE_PROJECT_ID=your_firebase_project_id

# Set to the origin serving your frontend
ALLOWED_ORIGINS=http://localhost:5500

# Required for ElevenLabs speech endpoints
ELEVENLABS_API_KEY=your_elevenlabs_api_key

# Optional voice configuration
ELEVENLABS_VOICE_ID=JBFqnCBsd6RMkjVDRZzb
ELEVENLABS_STT_MODEL_ID=scribe_v2
ELEVENLABS_TTS_MODEL_ID=eleven_flash_v2_5

# Optional model overrides
TEXT_MODEL=@cf/openai/gpt-oss-120b
VOICE_MODEL=@cf/zai-org/glm-4.7-flash
VISION_MODEL=@cf/meta/llama-3.2-11b-vision-instruct
DOC_MODEL=@cf/openai/gpt-oss-120b
# Optional comma-separated vision fallback models
VISION_FALLBACK_MODELS=@cf/qwen/qwen3.8-27b,@cf/meta/llama-4-scout-17b-16e-instruct
```

Start the API:

```bash
uvicorn main:app --reload
```

The API provides a health endpoint at `/health` and interactive API documentation at `/docs`.

### 2. Frontend

Serve the `frontend` directory using a local web server rather than opening the HTML file directly. The Firebase client configuration and API base URL are defined near the top of `frontend/index.html`. Update the API base URL when using a different backend deployment.

### 3. Firebase setup

Configure a Firebase project with:

1. **Authentication:** Enable the Email/Password provider.
2. **Realtime Database:** Create a database and apply user-scoped rules.
3. **Storage:** Create a Storage bucket and apply user-scoped access rules.
4. **Frontend configuration:** Confirm the Firebase web-app configuration in `frontend/index.html` matches your project.
5. **Backend verification:** Set `FIREBASE_PROJECT_ID` to the same project ID when the API should verify Firebase ID tokens.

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

These are examples; review and adapt the rules to the exact paths used by your Firebase deployment before publishing.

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

The backend directory is named `backed` in this repository.

## ATLAS Hackathon context

Tusu existed before the ATLAS Hackathon. This README does not claim that the entire project was created from scratch during the challenge. The accompanying **AI & Development Log** should clearly distinguish the pre-challenge baseline from the work completed during the challenge, with dated changes and the AI tools/models used. The final submission also requires its project PDF and a 60–90-second pitch video; this README does not replace those submission materials.

## Why Tusu matters

Accessibility should not be an extra step that users have to figure out. Tusu aims to make digital information easier to access through natural voice interaction, clear explanations, and flexible input methods.

**Technology should adapt to people, not people struggle with technology.**

---

Built for the ATLAS Hackathon: Prompt to Product.
