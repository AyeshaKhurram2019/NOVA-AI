# 🤖 NovaAI - Advanced AI Mobile Assistant

## 1. Project Overview & Objective
NovaAI is a sleek, feature-rich cross-platform mobile assistant application built with **Python (Kivy)** and designed to connect with modern LLM APIs. 

**Objective:** The core objective of this project is to provide a smooth, ChatGPT-like chat experience on mobile devices, featuring interactive message bubbles, custom AI personalities, and an automated cloud CI/CD pipeline via GitHub Actions to compile native Android APKs.

---

## 2. Tech Stack
To ensure high performance and cross-platform compatibility, the following technologies and tools are utilized:

| Component | Technology / Tool | Description |
| :--- | :--- | :--- |
| **Frontend Framework** | Python (Kivy) | Used for cross-platform mobile UI development (Android & iOS). |
| **Target SDK (Android)** | API 33+ | Aligned with modern mobile deployment standards. |
| **API Integration** | OpenAI / Groq API | Fetches real-time intelligent responses for chat queries. |
| **Packaging Tool** | Buildozer / Python-for-Android | Compiles Python code into a native Android APK package. |
| **CI/CD Pipeline** | GitHub Actions | Automated build testing and automatic cloud APK generation. |

---

## 3. Scope of the Project
NovaAI aims to provide users with a portable, customizable AI chat companion directly on their smartphones.

* **In-Scope:** Interactive chat user interface, real-time API communication, custom system mode switching, local state management, and automated cloud APK builds.
* **Out-of-Scope (Current Version):** Advanced offline local LLM execution, voice-to-text audio streaming, and multi-modal image generation.

---

## 4. Functional Requirements
Functional requirements define the core features and direct user-interactions within the application:

* **FR-1: Chat Message Interface:** Users must be able to type messages into an input bar and view conversation history in scrollable chat bubbles.
* **FR-2: AI API Communication:** The app must securely send user queries to an external LLM endpoint and display the generated response in real-time.
* **FR-3: Mode Switching:** Users must be able to switch between predefined AI modes (e.g., Coding Assistant, Study Helper, Casual Chat).
* **FR-4: Clear Chat History:** A quick-action button to clear current session logs and reset the conversation view.

---

## 5. Non-Functional Requirements
Non-functional requirements specify the criteria used to judge the operation, quality, and security of the system:

* **NFR-1: Performance & Speed:** Text rendering and UI response updates must execute smoothly without blocking the main event thread.
* **NFR-2: Security (API Key Protection):** Private API keys must not be hardcoded into public source files; they should be securely injected or configured via environment settings.
* **NFR-3: Usability (UI/UX):** Clean dark-mode aesthetics with readable contrast ratios and intuitive touch targets optimized for mobile screens.
* **NFR-4: Reliability & Error Handling:** Network failures or API timeouts must trigger intuitive error feedback rather than crashing the application.

---

## 6. Future Enhancements
Planned upgrades to scale the application in future release cycles:

* **Voice Input Integration:** Add microphone support for speech-to-text queries.
* **Chat History Persistence:** Save past chat threads locally using SQLite so users can revisit previous conversations.
* **Markdown Rendering:** Render code blocks, bold text, and lists cleanly inside the chat bubbles.

---

## 📄 License
This project is open-source and available under the MIT License.
