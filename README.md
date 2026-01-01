# File Organizer - AI-Powered File Renaming

An intelligent file organization tool that uses OpenAI to automatically rename PDF and image files based on their content. The app extracts text from files, analyzes it using AI, and renames files in the format: `date-person.name-issuer.name-brief.summary`.

## Features

- **Cross-platform web interface** - Works on Windows, Mac, and Linux (with WSL support)
- **Multiple file format support** - PDFs and images (JPG, PNG, TIFF, BMP, GIF)
- **Advanced PDF extraction** - Handles both text-based and scanned PDFs using multiple extraction methods:
  - pdfplumber (primary method)
  - PyPDF2 (fallback)
  - OCR for scanned PDFs (automatic detection)
- **AI-powered analysis** - Uses OpenAI to extract date, person names, and content descriptions
- **Flexible processing** - Upload files via web interface or process local folders
- **WSL path conversion** - Automatically converts Windows paths to WSL format
- **Smart fallbacks** - Uses current date when dates can't be extracted
- **Conflict resolution** - Automatically handles duplicate filenames
- **Preview mode** - Dry-run option to preview changes before applying
- **Batch processing** - Process multiple files at once

## Prerequisites

1. **Python 3.8 or higher**
2. **Tesseract OCR** (for image text extraction and scanned PDFs)
3. **Poppler** (for PDF to image conversion)
4. **OpenAI API Key**

### Installing System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr poppler-utils
```

**macOS:**
```bash
brew install tesseract poppler
```

**Windows:**
- Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
- Poppler: Download from https://github.com/oschwartz10612/poppler-windows/releases/

**Or use the automated installer (Linux/Mac only):**
```bash
./install_dependencies.sh
```

## Installation

1. **Clone or download this repository**

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On Mac/Linux:
source venv/bin/activate
```

3. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up your OpenAI API key:**

Create a `.env` file in the project root:
```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

## Usage

### Starting the Application

1. **Activate your virtual environment** (if using one)

2. **Run the Flask application:**
```bash
python app.py
```

3. **Open your web browser** and go to:
```
http://localhost:5000
```

### Using the Web Interface

#### Option 1: Upload Files

1. Click on the "Upload Files" tab
2. Click or drag files into the upload area
3. Select PDF or image files to organize
4. Check "Preview only" if you want to see the changes without applying them
5. Click "Process Files"
6. View the results showing original and new filenames

#### Option 2: Process Local Folder

1. Click on the "Process Local Folder" tab
2. Enter the full path to the folder containing files (e.g., `/home/user/documents` or `C:\Users\Documents`)
3. Optionally enter an output folder (leave empty to rename files in place)
4. Check "Preview only" for a dry run
5. Click "Process Folder"
6. View the processing results

## File Naming Format

Files are renamed using the format:
```
date-person.name-issuer.name-brief.summary.extension
```

**Examples:**
- `2024-12-30-john.doe-chase.bank-credit.card.statement.pdf`
- `2024-01-15-jane.smith-google-employment.letter.pdf`
- `2023-11-20-unknown-walmart-receipt.jpg`
- `2024-03-10-bob.johnson-kaiser.permanente-lab.results.pdf`

### Metadata Extraction

The AI analyzes file content to extract:
- **Date**: Any date mentioned in the document (document date, event date, etc.)
- **Person Name**: The most prominent person mentioned (sender, recipient, or subject)
  - Multi-word names use dots: `john.doe`, `jane.smith`
- **Issuer Name**: The organization that issued the document (bank, company, government agency, etc.)
  - Multi-word names use dots: `chase.bank`, `kaiser.permanente`
- **Brief Summary**: A brief 2-4 word description of the document
  - Multi-word summaries use dots: `credit.card.statement`, `employment.letter`

### Fallback Behavior

- If no date is found: Uses current date
- If no person name is found: Uses "unknown"
- If no issuer name is found: Uses "unknown"
- Brief summary is always generated based on document topic

## API Endpoints

The application provides REST API endpoints that can be used programmatically:

### Upload Files
```
POST /api/upload
Content-Type: multipart/form-data
Body: files[]
```

### Process Uploaded Files
```
POST /api/process
Content-Type: application/json
Body: { "session_id": "...", "dry_run": false }
```

### Process Local Folder
```
POST /api/process-local
Content-Type: application/json
Body: {
  "folder_path": "/path/to/folder",
  "output_folder": "/path/to/output",  // optional
  "dry_run": false
}
```

## Project Structure

```
file-organizer/
├── app.py                  # Flask web application
├── file_processor.py       # PDF and image text extraction
├── ai_analyzer.py          # OpenAI integration for content analysis
├── file_organizer.py       # Main orchestration logic
├── requirements.txt        # Python dependencies
├── .env                    # Environment variables (OpenAI API key)
├── .env.example            # Example environment file
├── static/
│   └── index.html         # Web interface
├── uploads/               # Temporary upload storage (auto-created)
└── processed/             # Processed files (auto-created)
```

## Configuration

### Environment Variables

- `OPENAI_API_KEY` - Your OpenAI API key (required)

### Application Settings

In `app.py`:
- `MAX_CONTENT_LENGTH` - Maximum file upload size (default: 50MB)
- `UPLOAD_FOLDER` - Temporary upload directory
- `PROCESSED_FOLDER` - Output directory for processed files

## Troubleshooting

### "Tesseract not found" error
Make sure Tesseract OCR is installed and added to your system PATH.

### "OpenAI API key not provided" error
Check that your `.env` file exists and contains a valid `OPENAI_API_KEY`.

### No text extracted from PDF
Some PDFs are scanned images. The app will try OCR, but results may vary based on image quality.

### Permission errors on file rename
Ensure you have write permissions to the folders you're processing.

## Cost Considerations

This app uses OpenAI's GPT-4o-mini model, which is cost-effective for text analysis:
- Typical cost: ~$0.001-0.002 per file
- The app truncates long documents to 3000 characters to minimize API costs

## Future Enhancements

- Dropbox integration for cloud file processing
- Support for additional file formats (Word docs, Excel, etc.)
- Batch download of processed files
- Custom filename templates
- Multi-language support

## License

This project is open source and available for personal and commercial use.

## Support

For issues, questions, or contributions, please open an issue on the project repository.
