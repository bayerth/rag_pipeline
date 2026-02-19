import os
import re
import logging


class SPORetriever:
    def __init__(self, content_path=None, text_path=None, logger=None):
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.content_path = content_path or os.path.join(base_dir, "data", "spo_content_en.txt")
        self.text_path = text_path or os.path.join(base_dir, "data", "spo_text_en.txt")
        self.logger = logger or logging.getLogger(__name__)
        self.toc = None

    def get_table_of_contents(self):
        """Returns the table of contents from the SPO."""
        self.logger.debug("Calling get_table_of_contents")
        if self.toc:
            self.logger.debug("Returning cached Table of Contents")
            return self.toc
        if not os.path.exists(self.content_path):
            self.logger.error(f"Table of contents file not found at {self.content_path}")
            return "Error: Table of contents file not found."

        with open(self.content_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Extract Table of Contents section
        match = re.search(r"## Table of Contents(.*?)(?=## A\. General Part|---|$)", content, re.S)
        if match:
            self.logger.debug("Successfully extracted Table of Contents")
            toc = match.group(1).strip()
            # Ensure it's readable: one line per paragraph, clean up multiple newlines
            lines = [line.rstrip() for line in toc.split("\n") if line.strip()]
            cleaned_lines = []
            for line in lines:
                # Remove leading list markers and whitespace
                line = re.sub(r"^[ \t]*-?[ \t]*", "", line)
                # Remove trailing page numbers and dots
                line = re.sub(r"\s*\.+\s*\d+$", "", line)
                line = re.sub(r"\s+\d+$", "", line)
                # Remove bold markers
                line = line.replace("**", "")

                if re.match(r"^[A-Z]\.", line):
                    # Main Parts: # A. General Part
                    cleaned_lines.append(f"# {line}")
                elif "§" in line:
                    # Paragraphs: ## §1 Scope and Structure
                    # Normalize § 1 to §1 and § 17 a to §17a
                    line = re.sub(r"§\s+", "§", line)
                    line = re.sub(r"(§\d+)\s+([a-z])", r"\1\2", line)
                    cleaned_lines.append(f"## {line}")
                else:
                    cleaned_lines.append(line)

            # Join with double newlines if it's for a RAG system to distinguish entries clearly,
            # but the user requested a specific compact format in their example.
            # I will use double newlines for sections but keep paragraphs together if needed.
            # Actually, the user example shows a newline between each.
            self.toc = "\n\n".join(cleaned_lines)
            return self.toc

        self.logger.warning("Table of Contents section not found, returning full content")
        return content.strip()

    def get_paragraph(self, paragraph_id):
        """Returns the content of a specific paragraph (e.g., '§ 8')."""
        paragraph_id = str(paragraph_id)  # to be sure
        self.logger.debug(f"Calling get_paragraph with id: {paragraph_id}")
        if not os.path.exists(self.text_path):
            self.logger.error(f"SPO text file not found at {self.text_path}")
            return "Error: SPO text file not found."

        with open(self.text_path, "r", encoding="utf-8") as f:
            text = f.read()

        # Normalize paragraph_id to handle cases like "8", "§8", "§ 8"
        pid = paragraph_id.strip()
        if not pid.startswith("§"):
            pid = "§ " + pid
        elif not pid.startswith("§ "):
            pid = pid.replace("§", "§ ")

        self.logger.debug(f"Normalized paragraph ID to: {pid}")

        # If it's something like "§ 8", we want to match exactly that.
        # However, the text has "§ 8" but also sometimes just starts content.
        # The pattern below tries to find § 8 at the start of a line.
        pattern = r"(?:^|\n)[ \t]*" + re.escape(pid) + r"\b(.*?)(?=\n§ \d+|\n[A-C]\. [A-Z]|$)"
        match = re.search(pattern, text, re.S)

        # If no match, try without the space after § in the search pattern if it failed
        if not match and " " in pid:
            pid_no_space = pid.replace(" ", "")
            self.logger.debug(f"Trying fallback without space: {pid_no_space}")
            pattern = r"(?:^|\n)[ \t]*" + re.escape(pid_no_space) + r"\b(.*?)(?=\n§ \d+|\n[A-C]\. [A-Z]|$)"
            match = re.search(pattern, text, re.S)

        if match:
            # Check if it was a header or TOC entry by checking if it contains "...."
            # (common in TOC) or if it's too short.
            all_matches = re.finditer(pattern, text, re.S)
            for m in all_matches:
                content = m.group(1).strip()
                if "...." not in content and len(content) > 20:
                    self.logger.debug(f"Found paragraph {pid}")
                    return f"{pid}\n{content}"

            # If all matches look like TOC, just return the last one or error
            self.logger.debug(f"Only found potential TOC entries for {pid}")
            return f"{pid}\n{match.group(1).strip()}"

        self.logger.warning(f"Paragraph {paragraph_id} not found")
        return f"Error: Paragraph {paragraph_id} not found."

    def get_paragraphs(self, paragraph_ids):
        self.logger.debug(f"Calling get_paragraphs with ids: {paragraph_ids}")
        return {pid: self.get_paragraph(pid) for pid in paragraph_ids}


if __name__ == "__main__":
    retriever = SPORetriever()
    print("TOC:")
    print(retriever.get_table_of_contents())
    print("\nParagraph 8:")
    print(retriever.get_paragraph("8"))
