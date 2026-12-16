# Anki Flashcard Generator

Generate high-yield **Anki Cloze deletion flashcards** (`{{c1::...}}`) automatically from **PDF documents**, **text notes**, or **copied clipboard text** using the **Google Gemini API**.

## Features

- **Multi-Source Input:** Choose between a Windows PDF file picker, a local `notes.txt` file, or text copied directly to your clipboard (`Ctrl + C`).
- **Interactive Browser Preview:** Automatically generates and opens a clickable `<topic>_preview.html` page to test your cards before importing.
- **Anki-Ready Output:** Includes `#separator:Semicolon`, `#html:true`, `#notetype:Cloze`, and `#tags column:3` headers for one-click import into Anki Desktop.
- **Automatic Archiving:** Saves timestamped backups of your source notes/PDFs and generated flashcards inside `archive/`.
- **Automatic Model Fallback:** Tries Google's flagship Gemini models first and retries automatically during temporary traffic spikes.

## Setup

### 1. Clone the Repository

```bash
git clone https://github.com/ismailkhan-17h/anki-flashcard-generator.git
cd anki-flashcard-generator
```

### 2. Create and Activate a Conda Environment

```bash
conda create --name anki python=3.11
conda activate anki
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Your Gemini API Key

Get a free API key from Google AI Studio (`aistudio.google.com`) and set it as an environment variable:

**Windows (PowerShell — Current Session):**
```powershell
$env:GEMINI_API_KEY="your_gemini_api_key"
```

**Windows (PowerShell — Permanent):**
```powershell
[Environment]::SetEnvironmentVariable("GEMINI_API_KEY", "your_gemini_api_key", "User")
```

**macOS / Linux:**
```bash
export GEMINI_API_KEY="your_gemini_api_key"
```

## Usage

1. Run the generator script:
   ```bash
   python generate_flashcards.py
   ```
2. Select an input source when prompted:
   - **`1` (PDF File):** Opens a file browser to pick any `.pdf` and saves cards to `<PDF_Name>_flashcards.txt`.
   - **`2` (`notes.txt`):** Reads from `notes.txt` in the project folder and saves cards to `flashcards.txt`.
   - **`3` (Clipboard):** Reads whatever text you copied (`Ctrl + C`) and saves cards to `flashcards.txt`.

## Importing Into Anki

1. Open **Anki Desktop** and go to **File > Import** (`Ctrl + Shift + I`).
2. Select the generated `.txt` file (`flashcards.txt` or `<PDF_Name>_flashcards.txt`).
3. Anki automatically detects **Cloze** note type, **Semicolon** separator, **HTML** formatting, and **Tags** in column 3.
4. Choose your target deck and click **Import**.
