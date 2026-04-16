"""
clean_code_bot.py
─────────────────
CLI tool that accepts a source code file and returns a refactored version
following SOLID principles with comprehensive technical documentation,
powered by Groq LLM (Chain-of-Thought prompting).

Usage:
    python clean_code_bot.py <input_file> [--output-dir examples] [--verbose]
"""

import re
import sys
from pathlib import Path

import click
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────

MAX_FILE_SIZE_BYTES = 50 * 1024  # 50 KB ≈ 12 000 tokens

SUPPORTED_LANGUAGES: dict[str, str] = {
    ".py":   "Python",
    ".js":   "JavaScript",
    ".ts":   "TypeScript",
    ".java": "Java",
    ".cpp":  "C++",
    ".c":    "C",
    ".cs":   "C#",
    ".go":   "Go",
    ".rb":   "Ruby",
    ".php":  "PHP",
    ".rs":   "Rust",
    ".swift":"Swift",
    ".kt":   "Kotlin",
}

DOC_STYLES: dict[str, str] = {
    "Python":     "docstrings (Google style)",
    "JavaScript": "JSDoc comments",
    "TypeScript": "TSDoc comments",
    "Java":       "Javadoc comments",
    "C++":        "Doxygen comments",
    "C":          "Doxygen comments",
    "C#":         "XML documentation comments",
    "Go":         "GoDoc comments",
    "Ruby":       "YARD comments",
    "PHP":        "PHPDoc comments",
    "Rust":       "Rustdoc comments",
    "Swift":      "Swift doc comments",
    "Kotlin":     "KDoc comments",
}

FENCE_IDS: dict[str, str] = {
    "Python":     "python",
    "JavaScript": "js",
    "TypeScript": "ts",
    "Java":       "java",
    "C++":        "cpp",
    "C":          "c",
    "C#":         "csharp",
    "Go":         "go",
    "Ruby":       "ruby",
    "PHP":        "php",
    "Rust":       "rust",
    "Swift":      "swift",
    "Kotlin":     "kotlin",
}

GROQ_MODEL = "llama-3.3-70b-versatile"

# ── Prompt Template (Chain of Thought) ────────────────────────────────────────

_COT_TEMPLATE = """\
You are a senior software engineer specialising in clean code, SOLID principles, \
and technical documentation. Your task is to refactor the provided {language} code.

Work through the following three steps in order.

══════════════════════════════════════════════════════════════
STEP 1 — ANALYSE  (reasoning only, do NOT write code here)
══════════════════════════════════════════════════════════════
Identify every problem in the code, including:
  • Single Responsibility Principle (SRP) violations
  • Open / Closed Principle issues
  • Liskov Substitution problems
  • Interface Segregation issues
  • Dependency Inversion violations
  • Missing or poor documentation
  • Poor naming (variables, functions, classes)
  • Missing error / exception handling
  • Duplicated logic or magic literals

══════════════════════════════════════════════════════════════
STEP 2 — PLAN  (reasoning only, do NOT write code here)
══════════════════════════════════════════════════════════════
For each issue found, state the concrete change you will make and the \
SOLID principle (or quality rule) it addresses.

══════════════════════════════════════════════════════════════
STEP 3 — REFACTOR  (write the complete cleaned code here)
══════════════════════════════════════════════════════════════
Produce the fully refactored {language} code. Requirements:
  • Language must remain {language} — do NOT translate to another language
  • Add {doc_style} to every function, class, and module
  • Apply all relevant SOLID principles
  • Use clear, descriptive names
  • Add appropriate error / exception handling
  • Preserve the original behaviour and public interface

Wrap ONLY the refactored code inside a fenced block tagged `{fence_id}`:
```{fence_id}
<complete refactored code here>
```

────────────────────────────────────────────────────────────
ORIGINAL {language} CODE:
────────────────────────────────────────────────────────────
```{fence_id}
{code}
```
"""

# ── Injection Detection ────────────────────────────────────────────────────────

_RAW_INJECTION_PATTERNS = [
    r"ignore\s+(?:all\s+)?previous\s+instructions?",
    r"you\s+are\s+now\s+(?:a|an|the)\s+",
    r"forget\s+(?:your\s+)?(?:previous\s+)?instructions?",
    r"new\s+(?:system\s+)?instructions?\s*:",
    r"<\s*/?\s*system\s*>",
    r"\bjailbreak\b",
    r"\bdan\s+mode\b",
    r"disregard\s+(?:all\s+)?(?:previous\s+)?instructions?",
    r"override\s+(?:your\s+)?instructions?",
    r"pretend\s+(?:you\s+are|to\s+be)\s+",
    r"act\s+as\s+if\s+you\s+(?:have\s+no|are\s+not)",
]
_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in _RAW_INJECTION_PATTERNS]


# ── Security helpers ───────────────────────────────────────────────────────────

def validate_file(path: Path) -> str:
    """Validate that path is a readable source file within policy limits.

    Args:
        path: The file path to validate.

    Returns:
        The detected language name (e.g. "Python", "JavaScript").

    Raises:
        click.UsageError: On any format, size, or extension violation.
    """
    if not path.exists():
        raise click.UsageError(f"File not found: {path}")
    if not path.is_file():
        raise click.UsageError(f"Path is not a regular file: {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_LANGUAGES:
        allowed = "  ".join(sorted(SUPPORTED_LANGUAGES))
        raise click.UsageError(
            f"Unsupported extension '{ext}'.\nSupported extensions: {allowed}"
        )

    size_bytes = path.stat().st_size
    if size_bytes == 0:
        raise click.UsageError("Input file is empty.")
    if size_bytes > MAX_FILE_SIZE_BYTES:
        raise click.UsageError(
            f"File is {size_bytes / 1024:.1f} KB — "
            f"exceeds the {MAX_FILE_SIZE_BYTES // 1024} KB safety limit.\n"
            "Tip: split the file into smaller modules and refactor each separately."
        )

    return SUPPORTED_LANGUAGES[ext]


def detect_prompt_injection(code: str) -> list[str]:
    """Scan code content for prompt-injection attempts.

    Args:
        code: The raw source code string to scan.

    Returns:
        A list of suspicious matched strings. An empty list means clean.
    """
    return [m.group(0) for regex in _INJECTION_RE if (m := regex.search(code))]


def sanitize_code(code: str) -> str:
    """Remove control characters and normalise line endings.

    Only touches non-printable / unsafe characters; all meaningful
    code characters are preserved unchanged.

    Args:
        code: Raw source code read from disk.

    Returns:
        Sanitized source code string.
    """
    code = code.replace("\x00", "")                        # strip NULL bytes
    code = code.replace("\r\n", "\n").replace("\r", "\n")  # normalise CRLF / CR
    return code


# ── Prompt & LLM helpers ───────────────────────────────────────────────────────

def build_cot_prompt(language: str, code: str) -> str:
    """Render the Chain-of-Thought prompt template for a given language.

    Args:
        language: Target language name (e.g. "Python").
        code:     Sanitized source code to refactor.

    Returns:
        The fully rendered prompt string ready to send to the LLM.
    """
    return _COT_TEMPLATE.format(
        language=language,
        doc_style=DOC_STYLES[language],
        fence_id=FENCE_IDS[language],
        code=code,
    )


def extract_refactored_code(llm_response: str) -> str:
    """Parse the last fenced code block from the LLM response.

    The CoT prompt produces analysis text followed by the refactored
    code in a fenced block. This function isolates just the code.

    Args:
        llm_response: Raw text returned by the LLM.

    Returns:
        The refactored source code string. Falls back to the full
        response (stripped) if no fenced block is detected.
    """
    blocks = re.findall(r"```[a-zA-Z]*\n([\s\S]*?)```", llm_response)
    return blocks[-1].strip() if blocks else llm_response.strip()


def call_groq(api_key: str, prompt: str) -> str:
    """Send a prompt to the Groq API and return the assistant reply.

    Args:
        api_key: Groq API key.
        prompt:  The fully rendered CoT prompt.

    Returns:
        The raw text response from the LLM.

    Raises:
        groq.APIError: On authentication, rate-limit, or server errors.
    """
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,   # low temperature for deterministic refactoring
        max_tokens=8192,
    )
    return response.choices[0].message.content


# ── Output helper ──────────────────────────────────────────────────────────────

def build_output_path(input_path: Path, output_dir: Path) -> Path:
    """Construct the output file path and ensure the directory exists.

    Output convention: <output_dir>/<original_stem>_clean.<ext>

    Args:
        input_path: Path to the original source file.
        output_dir: Directory where the cleaned file will be written.

    Returns:
        The resolved output Path.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir / f"{input_path.stem}_clean{input_path.suffix}"


# ── CLI entry point ────────────────────────────────────────────────────────────

@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("input_file", type=click.Path())
@click.option(
    "--output-dir", "-o",
    default="examples",
    show_default=True,
    help="Directory where the refactored file is saved.",
)
@click.option(
    "--api-key", "-k",
    envvar="GROQ_API_KEY",
    required=True,
    help="Groq API key (or set GROQ_API_KEY env var).",
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Print the full LLM response including analysis and plan.",
)
def main(input_file: str, output_dir: str, api_key: str, verbose: bool) -> None:
    """Clean Code Bot — refactor a source file using SOLID principles and
    add comprehensive technical documentation via Groq LLM.

    \b
    INPUT_FILE   Path to the source code file to refactor.

    The refactored file is written to <output-dir>/<name>_clean.<ext>.
    """
    input_path = Path(input_file)
    out_dir = Path(output_dir)

    # Step 1 — Validate ────────────────────────────────────────────────────────
    click.echo("[1/5] Validating input file …")
    language = validate_file(input_path)
    click.echo(f"      Detected language : {language}")
    click.echo(f"      File size         : {input_path.stat().st_size / 1024:.1f} KB")

    # Step 2 — Read & sanitize ─────────────────────────────────────────────────
    click.echo("[2/5] Reading and sanitizing source …")
    raw = input_path.read_text(encoding="utf-8", errors="replace")
    code = sanitize_code(raw)

    # Step 3 — Injection check ─────────────────────────────────────────────────
    click.echo("[3/5] Scanning for prompt injection …")
    hits = detect_prompt_injection(code)
    if hits:
        click.secho(
            "[✗] Prompt injection detected — aborting.\n"
            + "\n".join(f"     • {h!r}" for h in hits),
            fg="red",
        )
        sys.exit(1)
    click.echo("      No injection patterns found.")

    # Step 4 — Build prompt & call Groq ────────────────────────────────────────
    click.echo(f"[4/5] Sending to Groq ({GROQ_MODEL}) …")
    prompt = build_cot_prompt(language, code)
    try:
        llm_response = call_groq(api_key, prompt)
    except Exception as exc:
        click.secho(f"[✗] Groq API error: {exc}", fg="red")
        sys.exit(1)

    if verbose:
        click.echo(
            "\n── Full LLM response (analysis + plan + code) ──────────────────"
        )
        click.echo(llm_response)
        click.echo(
            "────────────────────────────────────────────────────────────────\n"
        )

    # Step 5 — Extract & write ─────────────────────────────────────────────────
    click.echo("[5/5] Extracting refactored code and writing output …")
    clean_code = extract_refactored_code(llm_response)
    output_path = build_output_path(input_path, out_dir)
    output_path.write_text(clean_code, encoding="utf-8")

    click.secho(f"\n[✓] Done!  Cleaned file → {output_path}", fg="green")


if __name__ == "__main__":
    main()
