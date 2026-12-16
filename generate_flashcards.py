import re
import shutil
import time
import tkinter as tk
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog
from google import genai
from google.genai import errors, types

script_dir = Path(__file__).resolve().parent
archive_dir = script_dir / "archive"
archive_dir.mkdir(exist_ok=True)
date_stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

client = genai.Client()


def get_clean_topic(default_name: str) -> str:
    raw = input(f"Enter a topic name for these notes (default: {default_name}): ").strip()
    cleaned = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in raw).strip("_")
    return cleaned or default_name


def save_and_open_html(raw_cards_text: str, html_path: Path, title: str) -> None:
    cards_html = []
    for line in raw_cards_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ";" not in line:
            continue

        parts = line.split(";")
        front = parts[0].strip()
        extra = parts[1].strip() if len(parts) > 1 else ""
        tag = parts[2].strip() if len(parts) > 2 else ""

        interactive_front = re.sub(
            r"\{\{c\d+::(.*?)\}\}",
            r'<span class="cloze" onclick="this.classList.toggle(\'revealed\')" data-ans="\1">[ ... ]</span>',
            front,
        )
        tag_badge = f'<span class="tag">{tag}</span>' if tag else ""
        cards_html.append(
            f'<div class="card">'
            f'<div class="header">{tag_badge}</div>'
            f'<div class="front">{interactive_front}</div>'
            f'<div class="extra">{extra}</div>'
            f'</div>'
        )

    page = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{title} Flashcards</title>
<style>
  body {{ font-family: system-ui, sans-serif; max-width: 720px; margin: 40px auto; background: #f5f7fa; color: #1e293b; }}
  .card {{ background: #fff; padding: 18px 22px; margin-bottom: 14px; border-radius: 10px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }}
  .header {{ display: flex; justify-content: flex-end; margin-bottom: 6px; }}
  .tag {{ font-size: 0.75rem; background: #e2e8f0; color: #475569; padding: 2px 8px; border-radius: 999px; font-weight: 600; }}
  .front {{ font-size: 1.1rem; line-height: 1.5; }}
  .extra {{ margin-top: 8px; font-size: 0.9rem; color: #64748b; }}
  code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 4px; color: #0f172a; }}
  .cloze {{ background: #dbeafe; color: #1d4ed8; font-weight: 700; padding: 2px 8px; border-radius: 5px; cursor: pointer; }}
  .cloze.revealed {{ font-size: 0; }}
  .cloze.revealed::after {{ content: attr(data-ans); font-size: 1.1rem; background: #dcfce7; color: #15803d; padding: 2px 8px; border-radius: 5px; }}
</style></head><body><h2>{title} Flashcards (Click blue boxes to reveal)</h2>
{''.join(cards_html)}</body></html>"""

    html_path.write_text(page, encoding="utf-8")
    webbrowser.open(html_path.as_uri())


print("Choose input source:")
print("1 - Select a PDF file")
print("2 - Read from notes.txt")
print("3 - Use copied text from Clipboard (Ctrl+C)")
choice = input("Enter 1, 2, or 3: ").strip()

uploaded_pdf = None
text_input = None

if choice == "1":
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    pdf_file = filedialog.askopenfilename(
        title="Select any PDF to convert into Anki Flashcards",
        filetypes=[("PDF Files", "*.pdf")],
    )
    root.destroy()
    if not pdf_file:
        print("No PDF selected. Exiting.")
        raise SystemExit

    pdf_path = Path(pdf_file)
    source_label = pdf_path.stem
    output_file = script_dir / f"{source_label}_flashcards.txt"
    print(f"Uploading '{pdf_path.name}'...")
    uploaded_pdf = client.files.upload(file=str(pdf_path))

elif choice == "2":
    notes_file = script_dir / "notes.txt"
    if not notes_file.exists():
        print(f"Create '{notes_file}' first and paste your notes inside.")
        raise SystemExit
    text_input = notes_file.read_text(encoding="utf-8")
    source_label = get_clean_topic("notes")
    output_file = script_dir / "flashcards.txt"

elif choice == "3":
    root = tk.Tk()
    root.withdraw()
    try:
        text_input = root.clipboard_get()
    except tk.TclError:
        print("Clipboard is empty. Copy some text (Ctrl+C) and try again.")
        raise SystemExit
    finally:
        root.destroy()
    source_label = get_clean_topic("clipboard")
    output_file = script_dir / "flashcards.txt"

else:
    print("Invalid choice. Run again and enter 1, 2, or 3.")
    raise SystemExit

prompt = """You are creating Anki Cloze flashcards from the attached PDF for exam revision.
Goal: every card should be instantly clear, test ONE fact, and make sense on its own months from now.

OUTPUT FORMAT (strict)
- Output these 4 header lines exactly ONCE at the very top, never repeated:
#separator:Semicolon
#html:true
#notetype:Cloze
#tags column:3
- Then one card per line: Text;Extra;Tag
- No markdown fences, numbering, blank lines, intro, or outro.
- NEVER use a semicolon inside Text, Extra, or Tag. Use commas or dashes instead.

TEXT RULES
1. One complete, natural sentence, 8-15 words. No fragments.
2. Self-contained: never mention "the slides", "the PDF", "this chapter", or "as discussed".
   Name the subject explicitly (e.g. "In Scrum..." / "In UML..." / "In cohesion...").
3. Hide exactly ONE key term, formula, or number with {{c1::...}}. The hidden part must be 1-4 words.
4. The sentence must have only ONE sensible answer. Add enough context so the blank cannot be guessed two ways.
5. Never hide filler words, verbs like "is/are", or whole sentences. Hide the concept being tested.
6. Wrap the hidden key term in <b>...</b>. Wrap formulas or code in <code>...</code>. Use no other HTML.
7. Do not use two near-synonyms in the sentence (e.g. "linear and sequential"), because the blank becomes ambiguous.
8. For acronyms, hide the acronym itself or its expansion, never a long phrase over 4 words.

EXTRA RULES
1. 3-6 words that HELP recall without revealing the answer: a mnemonic, a contrast, a "why", or the expansion of an acronym.
2. Never repeat the answer or just label the topic ("Scrum basics" is bad, "Servant leader, removes blockers" is good).
3. Never use cryptic codes or abbreviations the learner would not understand later.

TAG RULES
- Third field = topic tag matching the PDF section, using underscores, no spaces.
- Use ONLY these tags, and pick the one that fits best:
  Intro_SE, SDLC_Models, Ethics, Requirements, UML, Design_Cohesion_Coupling, Architecture, UI_Design, Scrum, Estimation, Testing, Maintenance, SQA_SCM, Security, DevOps
- If the PDF has a topic not listed, create a similar tag in the same style.

CONTENT RULES
- Cover every exam-relevant definition, formula, comparison, ordering, and classification in the PDF.
- Split lists into separate cards (one item per card, with the list name in the sentence).
- For paired concepts (verification vs validation, include vs extend), make one card for each side.
- Skip trivia: author names, dates, page references, examples with no testable point.
- No duplicate or near-duplicate cards.
- Keep cards in the same order as the PDF.

EXAMPLE LINES
In Scrum, the <b>{{c1::Scrum Master}}</b> removes obstacles for the team.;Servant leader, not a manager;Scrum
In UML use cases, an <b>{{c1::extend}}</b> relationship means optional or conditional behaviour.;Think "extra", not required;UML
McCabe's cyclomatic complexity for one graph is <code>V(G) = {{c1::E - N + 2}}</code>.;E = edges, N = nodes;Testing
Passing a whole struct when only one field is needed is <b>{{c1::stamp}}</b> coupling.;Too much data shared;Design_Cohesion_Coupling
In the Spiral model, the radius represents <b>{{c1::cumulative cost}}</b>.;Angle represents progress;SDLC_Models

Before outputting, silently check each card: self-contained, one answer, exactly 3 fields, no semicolons inside fields, Extra doesn't leak the answer."""

contents = [uploaded_pdf, prompt] if uploaded_pdf else f"{prompt}\n\nStudy Material:\n{text_input}"
models_to_try = ["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.6-flash"]

for model_name in models_to_try:
    for attempt in range(2):
        try:
            print(f"Generating with {model_name} (try {attempt + 1})...")
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config=types.GenerateContentConfig(
                    temperature=0.4,
                    max_output_tokens=8192,
                ),
            )
            clean_lines = [
                line for line in response.text.strip().splitlines()
                if not line.strip().startswith("#")
            ]
            formatted_cards = (
                "#separator:Semicolon\n#html:true\n#notetype:Cloze\n#tags column:3\n"
                + "\n".join(clean_lines)
                + "\n"
            )

            # 1. Save ready-to-import flashcards in the main project folder
            output_file.write_text(formatted_cards, encoding="utf-8")

            # 2. Generate and open interactive HTML preview in browser
            html_preview = script_dir / f"{source_label}_preview.html"
            save_and_open_html(formatted_cards, html_preview, source_label)

            # 3. Archive both the source material and generated flashcards with date + topic
            archived_cards = archive_dir / f"{date_stamp}_{source_label}_flashcards.txt"
            archived_cards.write_text(formatted_cards, encoding="utf-8")

            if uploaded_pdf:
                shutil.copy2(pdf_path, archive_dir / f"{date_stamp}_{pdf_path.name}")
                client.files.delete(name=uploaded_pdf.name)
            else:
                archived_notes = archive_dir / f"{date_stamp}_{source_label}_notes.txt"
                archived_notes.write_text(text_input, encoding="utf-8")

            print(f"Done! Saved '{output_file.name}', opened '{html_preview.name}', and archived under '{date_stamp}_{source_label}_*'.")
            raise SystemExit
        except errors.ServerError:
            print(f"{model_name} busy (503), retrying in 5s...")
            time.sleep(5)
