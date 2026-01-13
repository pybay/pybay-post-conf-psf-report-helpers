#!/usr/bin/env python3
"""
Fetch questions from a Google Form URL and create a draft response file.

Usage:
    python src/fetch_current_survey.py <form_url> [--output FILENAME]

Example:
    python src/fetch_current_survey.py "https://docs.google.com/forms/d/e/.../viewform"
    python src/fetch_current_survey.py "https://docs.google.com/forms/d/e/.../viewform" --output results-and-reports/draft_response_2025.txt
"""

import argparse
import json
import os
import re
import urllib.request
from datetime import datetime

# Default output directory (relative to repo root)
DEFAULT_OUTPUT_DIR = "results-and-reports"


def fetch_form_html(url):
    """Fetch the HTML content of a Google Form."""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return response.read().decode('utf-8')


def extract_questions_from_form(html):
    """
    Extract questions from Google Form HTML.
    Google Forms embed form data as JSON in a script tag.
    """
    questions = []

    # Google Forms stores data in FB_PUBLIC_LOAD_DATA_ variable
    # Look for the JSON data embedded in the page
    match = re.search(r'var FB_PUBLIC_LOAD_DATA_ = (\[.+?\]);', html, re.DOTALL)

    if match:
        try:
            data = json.loads(match.group(1))
            # The form questions are typically in data[1][1]
            if len(data) > 1 and data[1] and len(data[1]) > 1:
                form_items = data[1][1]
                for item in form_items:
                    if item and len(item) > 1:
                        title = item[1] if len(item) > 1 else None
                        description = item[2] if len(item) > 2 else None
                        if title:
                            questions.append((title, description or ""))
        except (json.JSONDecodeError, IndexError, TypeError) as e:
            print(f"Warning: Could not parse form JSON: {e}")

    # Fallback: try regex extraction if JSON parsing failed
    if not questions:
        questions = extract_questions_regex(html)

    return questions


def extract_questions_regex(html):
    """
    Fallback extraction using regex patterns.
    Looks for question titles and descriptions in the HTML structure.
    """
    questions = []

    # Clean up HTML entities first
    html = html.replace('\\u0026', '&')
    html = html.replace('\\u003c', '<')
    html = html.replace('\\u003e', '>')
    html = html.replace("\\'", "'")
    html = html.replace('\\"', '"')

    # Pattern to find [null,"Title"],[null,"Description"] pairs in the JSON-like structure
    # This pattern appears for each question in Google Forms
    pattern = r'\[null,"([^"]+)"\],\[null,"([^"]+)"\]'
    matches = re.findall(pattern, html)

    seen = set()
    for title, description in matches:
        # Clean up the text
        title = clean_text(title)
        description = clean_text(description)

        # Skip duplicates and very short titles
        if title and len(title) > 2 and title not in seen:
            seen.add(title)
            questions.append((title, description))

    return questions


def clean_text(text):
    """Clean up extracted text from HTML/JSON."""
    if not text:
        return ""
    # Decode common HTML entities
    text = text.replace('&#39;', "'")
    text = text.replace('&quot;', '"')
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('\\n', ' ')
    text = text.strip()
    return text


def create_draft(questions, output_path, form_url):
    """Create draft response file with ## separators."""
    with open(output_path, 'w') as f:
        f.write(f"# PSF Event Report - Draft Response\n")
        f.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d')}\n")
        f.write(f"# Source: {form_url}\n")
        f.write(f"# Edit your responses below each question, then copy/paste into the form.\n")
        f.write("\n")

        for i, (title, description) in enumerate(questions, 1):
            f.write(f"## {i}. {title}\n")
            if description:
                f.write(f"{description}\n")
            f.write("\n")
            f.write("\n")
            f.write("\n")

    print(f"Created: {output_path}")
    print(f"Questions found: {len(questions)}")


def main():
    parser = argparse.ArgumentParser(
        description='Fetch Google Form questions and create draft response file',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example:
    python src/fetch_current_survey.py "https://docs.google.com/forms/d/e/.../viewform"
    python src/fetch_current_survey.py "https://docs.google.com/forms/d/e/.../viewform" --output results-and-reports/draft_2025.txt
        """
    )
    parser.add_argument('url', help='Google Form URL')
    parser.add_argument('--output', '-o', default=None,
                        help=f'Output path (default: {DEFAULT_OUTPUT_DIR}/draft_response_YYYY.txt)')

    args = parser.parse_args()

    if args.output is None:
        year = datetime.now().year
        args.output = os.path.join(DEFAULT_OUTPUT_DIR, f'draft_response_{year}.txt')

    # Create output directory if it doesn't exist
    output_dir = os.path.dirname(args.output)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created directory: {output_dir}")

    print(f"Fetching form: {args.url}")
    html = fetch_form_html(args.url)

    print("Extracting questions...")
    questions = extract_questions_from_form(html)

    if not questions:
        print("Error: Could not extract questions from form.")
        print("The form structure may have changed or the URL may be invalid.")
        return 1

    create_draft(questions, args.output, args.url)
    return 0


if __name__ == '__main__':
    exit(main())
