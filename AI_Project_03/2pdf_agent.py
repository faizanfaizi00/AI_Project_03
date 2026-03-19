#!/usr/bin/env python3
"""
AI-Powered Jupyter Notebook to PDF Converter
==============================================
This agent takes any Jupyter Notebook (.ipynb) file as input, intelligently
extracts its core components (markdown cells, code cells, and cell outputs),
and generates a professionally formatted PDF report.

Usage:
    python 2pdf_agent.py <notebook.ipynb> [-o output.pdf] [--title "Report Title"]
"""

import argparse
import json
import sys
import os
import re
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
    TA_CENTER,
    TA_LEFT,
    TA_JUSTIFY,
)
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    PageBreak,
    Table,
    TableStyle,
    Image,
    Preformatted,
    PageBreakIfNotEmpty,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pygments import highlight
from pygments.lexers import Python3Lexer, TextLexer

# Try to use a nice font, fallback to default
try:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    # Register a nice font if available, otherwise use built-in
    pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
    DEFAULT_FONT = 'DejaVuSans'
except:
    DEFAULT_FONT = 'Helvetica'


class PygmentsInlineFormatter:
    """Custom formatter that renders Pygments tokens as inline styles."""

    def __init__(self, **options):
        self.style = options.get('style', 'monokai')

    def format(self, tokensource, outfile):
        """Format tokens as styled ReportLab paragraphs."""
        result = []
        for ttype, value in tokensource:
            style = self.style
            if 'Token.Keyword' in str(ttype):
                color = '#F92672'  # Pink for keywords
            elif 'Token.Name' in str(ttype):
                color = '#A6E22E'  # Green for names
            elif 'Token.String' in str(ttype):
                color = '#E6DB74'  # Yellow for strings
            elif 'Token.Number' in str(ttype):
                color = '#AE81FF'  # Purple for numbers
            elif 'Token.Comment' in str(ttype):
                color = '#75715E'  # Gray for comments
                style = 'italic'
            elif 'Token.Operator' in str(ttype):
                color = '#F92672'  # Pink for operators
            elif 'Token.Punctuation' in str(ttype):
                color = '#F8F8F2'  # White for punctuation
            else:
                color = '#F8F8F2'  # Default white

            result.append((color, style, value))
        self._tokens = result


class NotebookToPDF:
    """Main class for converting Jupyter Notebooks to PDF."""

    def __init__(self, notebook_path: str, output_path: Optional[str] = None,
                 title: Optional[str] = None, page_size='A4'):
        self.notebook_path = Path(notebook_path)
        self.output_path = Path(output_path) if output_path else None
        self.title = title or self.notebook_path.stem.replace('_', ' ').title()

        self.page_size = A4 if page_size == 'A4' else letter
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

        self.elements = []
        self.toc_entries = []
        self.cell_count = 0

    def _setup_custom_styles(self):
        """Setup custom paragraph styles for the PDF."""
        # Title style
        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Title'],
            fontSize=28,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName=DEFAULT_FONT,
        ))

        # Section heading style
        self.styles.add(ParagraphStyle(
            name='SectionHeading',
            parent=self.styles['Heading1'],
            fontSize=18,
            textColor=colors.HexColor('#34495E'),
            spaceAfter=12,
            spaceBefore=20,
            borderPadding=10,
            borderColor=colors.HexColor('#3498DB'),
            borderWidth=0,
            fontName=DEFAULT_FONT,
        ))

        # Subheading style
        self.styles.add(ParagraphStyle(
            name='SubHeading',
            parent=self.styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#7F8C8D'),
            spaceAfter=10,
            spaceBefore=15,
            fontName=DEFAULT_FONT,
        ))

        # Markdown body style
        self.styles.add(ParagraphStyle(
            name='MarkdownBody',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=10,
            alignment=TA_JUSTIFY,
            fontName=DEFAULT_FONT,
        ))

        # Code block style
        self.styles.add(ParagraphStyle(
            name='CodeBlock',
            parent=self.styles['Code'],
            fontSize=9,
            textColor=colors.HexColor('#F8F8F2'),
            backgroundColor=colors.HexColor('#272822'),
            spaceAfter=10,
            leftIndent=20,
            rightIndent=20,
            fontName='Courier',
        ))

        # Output block style
        self.styles.add(ParagraphStyle(
            name='OutputBlock',
            parent=self.styles['Code'],
            fontSize=10,
            textColor=colors.HexColor('#2C3E50'),
            backgroundColor=colors.HexColor('#ECF0F1'),
            spaceAfter=15,
            leftIndent=20,
            rightIndent=20,
            fontName='Courier',
            borderPadding=10,
        ))

        # Error output style
        self.styles.add(ParagraphStyle(
            name='ErrorOutput',
            parent=self.styles['Code'],
            fontSize=10,
            textColor=colors.HexColor('#C0392B'),
            backgroundColor=colors.HexColor('#FADBD8'),
            spaceAfter=15,
            leftIndent=20,
            rightIndent=20,
            fontName='Courier',
        ))

        # TOC style
        self.styles.add(ParagraphStyle(
            name='TOCTitle',
            parent=self.styles['Heading1'],
            fontSize=20,
            textColor=colors.HexColor('#2C3E50'),
            spaceAfter=20,
            alignment=TA_CENTER,
            fontName=DEFAULT_FONT,
        ))

        # TOC entry style
        self.styles.add(ParagraphStyle(
            name='TOCEntry',
            parent=self.styles['Normal'],
            fontSize=11,
            textColor=colors.HexColor('#34495E'),
            spaceAfter=5,
            fontName=DEFAULT_FONT,
        ))

    def parse_notebook(self) -> dict:
        """Parse the Jupyter notebook JSON file."""
        with open(self.notebook_path, 'r', encoding='utf-8') as f:
            notebook = json.load(f)

        # Extract metadata
        metadata = notebook.get('metadata', {})

        # Extract cells
        cells = notebook.get('cells', [])

        # Extract notebook info
        nb_info = {
            'title': metadata.get('title', self.notebook_path.stem),
            'kernelspec': metadata.get('kernelspec', {}),
            'cells': cells,
            'nbformat': notebook.get('nbformat', 4),
            'nbformat_minor': notebook.get('nbformat_minor', 0),
        }

        return nb_info

    def create_title_page(self):
        """Create the title page with header and metadata."""
        # Title
        self.elements.append(Paragraph(self.title, self.styles['ReportTitle']))
        self.elements.append(Spacer(1, 0.3 * inch))

        # Subtitle with date
        date_str = datetime.now().strftime('%B %d, %Y')
        self.elements.append(Paragraph(
            f"Generated: {date_str}",
            self.styles['SubHeading']
        ))

        # File info
        self.elements.append(Spacer(1, 0.2 * inch))
        self.elements.append(Paragraph(
            f"Source: {self.notebook_path.name}",
            self.styles['MarkdownBody']
        ))

        # Add some vertical space
        self.elements.append(Spacer(1, 1.5 * inch))

        # Decorative line
        table = Table([['']], colWidths=[4*inch], rowHeights=[2])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#3498DB')),
        ]))
        self.elements.append(table)

        self.elements.append(PageBreak())

    def create_table_of_contents(self):
        """Create table of contents page."""
        self.elements.append(Paragraph("Table of Contents", self.styles['TOCTitle']))
        self.elements.append(Spacer(1, 0.3 * inch))

        for entry in self.toc_entries:
            # Create TOC entry with dots leader
            entry_text = entry['title']
            page_num = str(entry['page'])

            # Create a simple TOC entry
            toc_text = f"{entry_text}"
            self.elements.append(Paragraph(toc_text, self.styles['TOCEntry']))
            self.elements.append(Spacer(1, 0.1 * inch))

        self.elements.append(PageBreak())

    def process_markdown(self, cell: dict) -> list:
        """Process a markdown cell and return styled paragraphs."""
        source = cell.get('source', [])
        if isinstance(source, list):
            source = ''.join(source)

        paragraphs = []

        # Split by double newlines to get separate paragraphs
        raw_paragraphs = re.split(r'\n\s*\n', source)

        for para in raw_paragraphs:
            para = para.strip()
            if not para:
                continue

            # Handle headings
            if para.startswith('### '):
                paragraphs.append(Paragraph(
                    para[4:], self.styles['SubHeading']
                ))
            elif para.startswith('## '):
                # Add to TOC
                self.cell_count += 1
                self.toc_entries.append({
                    'title': para[3:],
                    'page': self.cell_count
                })
                paragraphs.append(Paragraph(
                    para[3:], self.styles['SectionHeading']
                ))
            elif para.startswith('# '):
                # Add to TOC
                self.cell_count += 1
                self.toc_entries.append({
                    'title': para[2:],
                    'page': self.cell_count
                })
                paragraphs.append(Paragraph(
                    para[2:], self.styles['SectionHeading']
                ))
            else:
                # Process inline formatting
                formatted = self._format_markdown_inline(para)
                # Try to create paragraph, fall back to plain text if it fails
                try:
                    paragraphs.append(Paragraph(
                        formatted, self.styles['MarkdownBody']
                    ))
                except Exception:
                    # Fall back to plain text if formatting fails
                    safe_text = para.replace('<', '&lt;').replace('>', '&gt;')
                    paragraphs.append(Paragraph(
                        safe_text, self.styles['MarkdownBody']
                    ))

        return paragraphs

    def _format_markdown_inline(self, text: str) -> str:
        """Convert markdown inline formatting to ReportLab formatting."""
        # Escape HTML special characters first to prevent conflicts
        text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

        # Bold: **text** or __text__ (requires non-empty content)
        def replace_bold(match):
            content = match.group(1).strip()
            if not content:
                return match.group(0)
            return f'<b>{content}</b>'

        # Only match **text** where text doesn't contain ** or __
        text = re.sub(r'\*\*([^\*_]+)\*\*', replace_bold, text)
        text = re.sub(r'__([^_*]+)__', replace_bold, text)

        # Italic: *text* or _text_ (requires non-empty content, not adjacent to other *)
        def replace_italic(match):
            content = match.group(1).strip()
            if not content:
                return match.group(0)
            return f'<i>{content}</i>'

        text = re.sub(r'(?<!\*)\*([^\*]+)\*(?!\*)', replace_italic, text)
        text = re.sub(r'(?<!_)_([^_]+)_(?!_)', replace_italic, text)

        # Code: `code`
        text = re.sub(r'`([^`]+)`', r'<font face="Courier" size="10">\1</font>', text)

        # Links: [text](url)
        text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<link href="\2"><u>\1</u></link>', text)

        # Lists: - item or * item
        bullet_char = '\u2022'
        text = re.sub(r'^(\s*)([-*])\s+', r'\g<1>' + bullet_char + ' ', text, flags=re.MULTILINE)
        text = re.sub(r'^(\s*)(\d+)\.\s+', r'\g<1>\g<2>. ', text, flags=re.MULTILINE)

        return text

    def process_code_cell(self, cell: dict) -> list:
        """Process a code cell with syntax highlighting."""
        source = cell.get('source', [])
        if isinstance(source, list):
            source = ''.join(source)

        elements = []

        # Create code block with syntax highlighting
        lexer = Python3Lexer()
        formatter = PygmentsInlineFormatter(style='monokai')

        # Use preformatted text for code
        code_lines = source.split('\n')
        max_line_len = max(len(line) for line in code_lines) if code_lines else 80

        # Clean the source for preformatted text
        clean_source = source.rstrip()

        # Create styled code block
        code_style = self.styles['CodeBlock']

        # Use Preformatted for exact code display
        elements.append(Preformatted(clean_source, code_style))

        # Process outputs
        outputs = cell.get('outputs', [])
        if outputs:
            elements.extend(self.process_outputs(outputs))

        return elements

    def process_outputs(self, outputs: list) -> list:
        """Process cell outputs (text, images, errors)."""
        elements = []

        for output in outputs:
            output_type = output.get('output_type', '')

            if output_type == 'stream':
                # Standard output stream
                text = ''.join(output.get('text', []))
                if text.strip():
                    elements.append(Preformatted(
                        text.rstrip(),
                        self.styles['OutputBlock']
                    ))

            elif output_type == 'execute_result' or output_type == 'display_data':
                # Text output
                if 'text/plain' in output.get('data', {}):
                    text = ''.join(output['data']['text/plain'])
                    if text.strip():
                        elements.append(Preformatted(
                            text.rstrip(),
                            self.styles['OutputBlock']
                        ))

                # Image output
                if 'image/png' in output.get('data', {}):
                    import base64
                    img_data = output['data']['image/png']
                    if isinstance(img_data, str):
                        img_bytes = base64.b64decode(img_data)
                    else:
                        img_bytes = base64.b64decode(img_data)

                    img = Image(BytesIO(img_bytes))
                    img.drawHeight = img.drawHeight * 0.8
                    img.drawWidth = img.drawWidth * 0.8

                    # Limit image width
                    max_width = self.page_size[0] - 2 * inch
                    if img.drawWidth > max_width:
                        ratio = max_width / img.drawWidth
                        img.drawWidth = max_width
                        img.drawHeight = img.drawHeight * ratio

                    elements.append(img)
                    elements.append(Spacer(1, 0.2 * inch))

            elif output_type == 'error':
                # Error traceback
                traceback = ''.join(output.get('traceback', []))
                if traceback.strip():
                    elements.append(Paragraph(
                        "Error:",
                        self.styles['SubHeading']
                    ))
                    elements.append(Preformatted(
                        traceback.rstrip(),
                        self.styles['ErrorOutput']
                    ))

        return elements

    def build_pdf(self):
        """Build the complete PDF document."""
        # Parse the notebook
        nb_info = self.parse_notebook()
        cells = nb_info['cells']

        # Create title page
        self.create_title_page()

        # Process cells
        for cell in cells:
            cell_type = cell.get('cell_type', 'code')

            if cell_type == 'markdown':
                # Add section header
                self.cell_count += 1
                paragraphs = self.process_markdown(cell)
                self.elements.extend(paragraphs)

            elif cell_type == 'code':
                # Process code cell
                code_elements = self.process_code_cell(cell)
                self.elements.extend(code_elements)

            # Add space between cells
            self.elements.append(Spacer(1, 0.2 * inch))

        # Go back and add TOC after title page
        # We need to rebuild to add TOC in the right place
        # For simplicity, we'll add it after title page

    def save(self):
        """Save the PDF to file."""
        if self.output_path is None:
            self.output_path = self.notebook_path.with_suffix('.pdf')

        # Create the PDF document
        doc = SimpleDocTemplate(
            str(self.output_path),
            pagesize=self.page_size,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72,
        )

        # Build the content
        self.build_pdf()

        # Insert TOC after title page (first element after title)
        if len(self.elements) > 1:
            # Find where to insert TOC (after first PageBreak)
            toc_insert_pos = 1
            for i, elem in enumerate(self.elements):
                if isinstance(elem, PageBreak):
                    toc_insert_pos = i + 1
                    break

            # Create TOC and insert
            toc_elements = []
            toc_elements.append(Paragraph("Table of Contents", self.styles['TOCTitle']))
            toc_elements.append(Spacer(1, 0.3 * inch))

            for entry in self.toc_entries:
                toc_text = f"{entry['title']} ............. {entry['page']}"
                toc_elements.append(Paragraph(toc_text, self.styles['TOCEntry']))
                toc_elements.append(Spacer(1, 0.1 * inch))

            toc_elements.append(PageBreak())

            # Insert TOC
            self.elements = (self.elements[:toc_insert_pos] +
                           toc_elements +
                           self.elements[toc_insert_pos:])

        # Add page numbers using canvas
        def add_page_number(canvas, doc):
            page_num = canvas.getPageNumber()
            text = f"Page {page_num}"
            canvas.drawRightString(
                doc.pagesize[0] - 72,
                30,
                text
            )

            # Add header
            header_text = self.title[:50] + ("..." if len(self.title) > 50 else "")
            canvas.drawString(72, doc.pagesize[1] - 30, header_text)

        # Build the PDF
        doc.build(self.elements, onFirstPage=add_page_number, onLaterPages=add_page_number)

        return str(self.output_path)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Convert Jupyter Notebooks to professionally formatted PDF'
    )
    parser.add_argument(
        'notebook',
        help='Path to the Jupyter Notebook (.ipynb) file'
    )
    parser.add_argument(
        '-o', '--output',
        help='Output PDF file path (default: same as notebook with .pdf extension)'
    )
    parser.add_argument(
        '--title',
        help='Title for the PDF report (default: notebook filename)'
    )
    parser.add_argument(
        '--page-size',
        choices=['A4', 'letter'],
        default='A4',
        help='Page size (default: A4)'
    )

    args = parser.parse_args()

    # Validate input file
    notebook_path = Path(args.notebook)
    if not notebook_path.exists():
        print(f"Error: File not found: {notebook_path}", file=sys.stderr)
        sys.exit(1)

    if notebook_path.suffix.lower() != '.ipynb':
        print(f"Error: Expected .ipynb file, got: {notebook_path.suffix}", file=sys.stderr)
        sys.exit(1)

    # Create converter and generate PDF
    print(f"Converting: {notebook_path}")

    try:
        converter = NotebookToPDF(
            str(notebook_path),
            args.output,
            args.title,
            args.page_size
        )
        output_path = converter.save()
        print(f"PDF generated successfully: {output_path}")
    except Exception as e:
        print(f"Error generating PDF: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()