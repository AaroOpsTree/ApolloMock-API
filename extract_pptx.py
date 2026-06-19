import os
from pptx import Presentation

def extract_text_from_pptx(filepath):
    try:
        prs = Presentation(filepath)
        text_content = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text_content.append(shape.text)
        return "\n".join(text_content)
    except Exception as e:
        return f"Error extracting {filepath}: {e}"

def main():
    folder = "offering_decks"
    decks = [f for f in os.listdir(folder) if f.endswith((".pptx", ".ppt"))]
    
    with open("deck_analysis_output.txt", "w", encoding="utf-8") as out:
        for deck in decks:
            path = os.path.join(folder, deck)
            out.write(f"=== {deck} ===\n")
            text = extract_text_from_pptx(path)
            out.write(text)
            out.write("\n\n" + "="*40 + "\n\n")

if __name__ == "__main__":
    main()
