"""
Lab Report Generator using Groq API
Generates professional lab reports in .docx format using AI.
"""

import json
import argparse
import os
import re
from dotenv import load_dotenv
from groq import Groq
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH


# Load environment variables from .env file
load_dotenv()


class LabReportGenerator:
    """
    A class to generate lab reports using Groq AI and save them as Word documents.
    """

    def __init__(self, api_key: str = None, filename: str = None):
        """
        Initialize the LabReportGenerator.

        Args:
            api_key: Groq API key. If not provided, will try to get from environment.
            filename: Output filename for the report. Defaults to 'lab_report.docx'.
        """
        # Get API key from parameter, environment, or raise error
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError(
                "❌ Groq API key is required. Set GROQ_API_KEY in .env file or pass it as an argument."
            )

        # Initialize Groq client
        self.client = Groq(api_key=self.api_key)

        # Set output filename
        self.filename = filename or os.getenv("DEFAULT_OUTPUT_FILE", "lab_report.docx")

    def get_ai_response(self, prompt: str) -> dict:
        """
        Fetch structured response from Groq API.

        Args:
            prompt: The prompt describing what lab report to generate.

        Returns:
            dict: Structured lab report data with topic, objective, theory, implementation, conclusion.
        """
        system_prompt = """You are a professional lab report generator. Generate a comprehensive lab report in JSON format.

Your response MUST be a valid JSON object with the following structure:
{
    "topic": "The main topic/title of the lab report",
    "objective": ["List of objectives as an array of strings"],
    "theory": "Detailed theoretical background with proper explanations",
    "implementation": "Well-formatted, multi-line code with proper indentation. Use \\n for newlines.",
    "conclusion": "A comprehensive conclusion summarizing the lab work"
}

IMPORTANT:
- The 'implementation' field should contain properly formatted code with clear comments
- Use proper indentation and line breaks in the code
- Make the theory section educational and detailed
- Provide multiple clear objectives as an array
- Keep the response as valid JSON only, no additional text"""

        full_response = ""

        # Using streaming to get the response
        completion = self.client.chat.completions.create(
            model="moonshotai/kimi-k2-instruct-0905",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.6,
            max_completion_tokens=4096,
            top_p=1,
            stream=True,
            stop=None,
        )

        print("🤖 Generating lab report content", end="", flush=True)

        for chunk in completion:
            content = chunk.choices[0].delta.content or ""
            full_response += content
            print(".", end="", flush=True)

        print(" Done!")

        # Parse the JSON response
        try:
            # Try to extract JSON from the response
            json_match = re.search(r'\{[\s\S]*\}', full_response)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(full_response)
            return data
        except json.JSONDecodeError as e:
            print(f"⚠️ Warning: Failed to parse JSON response: {e}")
            print("📄 Raw response:")
            print(full_response[:500] + "..." if len(full_response) > 500 else full_response)
            # Return a basic structure if parsing fails
            return {
                "topic": "Lab Report",
                "objective": ["Unable to parse AI response"],
                "theory": full_response,
                "implementation": "",
                "conclusion": "Please try again with a different prompt.",
            }

    def generate_document(self, data: dict):
        """
        Generate lab report as a .docx file.

        Args:
            data: Dictionary containing topic, objective, theory, implementation, conclusion.
        """
        doc = Document()

        # Set margins (Top=0.75, Bottom=1, Left/Right=0.625)
        for section in doc.sections:
            section.top_margin = Inches(0.75)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(0.625)
            section.right_margin = Inches(0.625)

        # --- Formatting helpers ---
        def add_header(text: str):
            """Add a main header to the document."""
            p = doc.add_paragraph(text.upper())
            run = p.runs[0]
            run.font.size = Pt(16)
            run.bold = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

        def add_subheader(text: str):
            """Add a subheader to the document."""
            p = doc.add_paragraph(text)
            run = p.runs[0]
            run.font.size = Pt(14)
            run.bold = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

        def add_paragraph(text: str):
            """Add a regular paragraph to the document."""
            p = doc.add_paragraph(text)
            run = p.runs[0]
            run.font.size = Pt(12)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        def add_code(text: str):
            """Add code block to the document."""
            p = doc.add_paragraph(text)
            run = p.runs[0]
            run.font.size = Pt(11)
            run.font.name = "Consolas"
            run.italic = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT

        # --- Start Writing Report ---
        add_header(f"TOPIC: {data.get('topic', 'Lab Report')}")

        add_subheader("1. OBJECTIVE")
        objectives = data.get("objective", [])
        if isinstance(objectives, list):
            for obj in objectives:
                obj_para = doc.add_paragraph(style="List Bullet")
                run = obj_para.add_run(obj)
                run.font.size = Pt(12)
        else:
            add_paragraph(str(objectives))

        add_subheader("2. THEORY")
        add_paragraph(data.get("theory", ""))

        add_subheader("3. IMPLEMENTATION")
        implementation = data.get("implementation", "")
        # Handle escaped newlines in the code
        if isinstance(implementation, str):
            implementation = implementation.replace("\\n", "\n")
        add_code(implementation)

        add_subheader("4. OUTPUT")
        add_paragraph("[Screenshot will be added here]")

        add_subheader("5. CONCLUSION")
        add_paragraph(data.get("conclusion", ""))

        # Save document
        doc.save(self.filename)
        print(f"✅ Lab report saved as {self.filename}")


def main():
    """Main entry point for the lab report generator."""
    parser = argparse.ArgumentParser(
        description="Generate Lab Report using Groq AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python lab_report_generator.py --prompt "Create a lab report on bubble sort in Java"
  python lab_report_generator.py --prompt "Binary search implementation" --file "binary_search_report.docx"
  python lab_report_generator.py  # Interactive mode
        """,
    )
    parser.add_argument(
        "--api",
        help="Your Groq API key (optional if set in .env)",
    )
    parser.add_argument(
        "--prompt",
        help="Prompt for generating the lab report",
    )
    parser.add_argument(
        "--file",
        help="Output file name (default: lab_report.docx)",
    )

    args = parser.parse_args()

    # Get API key from args or .env (no interactive prompt)
    api_key = args.api or os.getenv("GROQ_API_KEY")
    if not api_key:
        print("❌ Error: GROQ_API_KEY not found. Please set it in your .env file.")
        return 1

    prompt = args.prompt
    if not prompt:
        prompt = input("📝 Enter your lab report prompt: ").strip()

    filename = args.file
    if not filename:
        filename_input = input(
            "📂 Enter output file name (press Enter for default 'lab_report.docx'): "
        ).strip()
        filename = filename_input or "lab_report.docx"

    # Ensure filename ends with .docx
    if not filename.endswith(".docx"):
        filename += ".docx"

    try:
        generator = LabReportGenerator(api_key=api_key, filename=filename)
        data = generator.get_ai_response(prompt)
        generator.generate_document(data)
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
