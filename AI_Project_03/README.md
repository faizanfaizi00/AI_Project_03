# Jupyter Notebook to PDF Converter

An AI-powered agent that takes any Jupyter Notebook (.ipynb) file as input, intelligently extracts its core components (markdown cells, code cells, and cell outputs), and generates a professionally formatted PDF report.

## Features

- **Accept any .ipynb file** - Simply pass the notebook path as an argument
- **Parse notebook JSON** - Extracts markdown cells, code cells, and outputs
- **Formatted markdown** - Supports headings, bold, italic, lists, and inline code
- **Syntax highlighting** - Styled code blocks with color-coded Python code
- **Output handling** - Includes text outputs, tables, error tracebacks in styled blocks
- **Professional PDF** - Features:
  - Title page with metadata
  - Table of contents with page numbers
  - Header with document title on each page
  - Page numbers at the bottom
  - Clean formatting and styling

## Requirements

- Python 3.11+
- reportlab - PDF generation
- pygments - Syntax highlighting
- pillow - Image processing (for embedded images)
- markdown - Markdown parsing

## Installation

1. Clone or download this repository

2. Install dependencies:
   ```bash
   pip install reportlab pygments pillow markdown
   ```

   Or using the virtual environment:
   ```bash
   .venv/Scripts/python.exe -m pip install reportlab pygments pillow markdown
   ```

## Usage

### Basic Usage

```bash
python 2pdf_agent.py notebook.ipynb
```

This will create a PDF with the same name as the notebook (e.g., `notebook.pdf`).

### Custom Output Path

```bash
python 2pdf_agent.py notebook.ipynb -o output.pdf
```

### Custom Title

```bash
python 2pdf_agent.py notebook.ipynb --title "My Analysis Report"
```

### Page Size Options

```bash
python 2pdf_agent.py notebook.ipynb --page-size letter
```

Available options: `A4` (default), `letter`

### All Options

```bash
python 2pdf_agent.py <input.ipynb> [-o output.pdf] [--title "Title"] [--page-size A4|letter]
```

## Examples

### Example 1: Simple Conversion

```bash
python 2pdf_agent.py analysis.ipynb
```

Output: `analysis.pdf`

### Example 2: Custom Output with Title

```bash
python 2pdf_agent.py data_science_project.ipynb -o "Data Science Report.pdf" --title "Data Science Project"
```

### Example 3: Using Python Directly

```python
from 2pdf_agent import NotebookToPDF

# Convert a notebook
converter = NotebookToPDF('notebook.ipynb', 'output.pdf', 'My Report')
converter.save()
print("PDF generated successfully!")
```

## Output Format

The generated PDF includes:

1. **Title Page**
   - Report title
   - Generation date
   - Source file name
   - Decorative header

2. **Table of Contents**
   - Lists all markdown headings
   - Page numbers for navigation

3. **Content Pages**
   - Formatted markdown with heading hierarchy
   - Styled code blocks with dark theme
   - Output blocks with light gray background
   - Error blocks with red background for tracebacks

4. **Headers & Footers**
   - Document title in header
   - Page numbers in footer

## Sample Notebook

A sample notebook (`sample_notebook.ipynb`) is included for testing. Generate its PDF:

```bash
python 2pdf_agent.py sample_notebook.ipynb
```

This creates `sample_notebook.pdf` or use:

```bash
python 2pdf_agent.py sample_notebook.ipynb -o sample_output.pdf
```

## Notes

- The converter handles various cell output types:
  - Text outputs (print statements, results)
  - DataFrames (displayed as tables)
  - Images (matplotlib plots, embedded images)
  - Error tracebacks (styled in red)

- Markdown formatting supported:
  - Headings (#, ##, ###)
  - Bold (**text**) and italic (*text*)
  - Inline code (`code`)
  - Lists (ordered and unordered)
  - Links ([text](url))
  - Blockquotes (> quote)

## License

MIT License

## Author

AI-Powered Jupyter Notebook to PDF Converter