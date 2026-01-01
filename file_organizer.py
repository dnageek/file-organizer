"""
File Organizer - Main orchestration module.
"""
import os
import shutil
import logging
from pathlib import Path
from file_processor import FileProcessor
from ai_analyzer import AIAnalyzer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FileOrganizer:
    """Orchestrates the file organization process."""

    def __init__(self, api_key=None):
        """Initialize the file organizer."""
        self.file_processor = FileProcessor()
        self.ai_analyzer = AIAnalyzer(api_key=api_key)

    def process_folder(self, folder_path, output_folder=None, dry_run=False):
        """
        Process all supported files in a folder.

        Args:
            folder_path: Path to folder containing files to organize
            output_folder: Optional output folder (if None, renames in place)
            dry_run: If True, don't actually rename files, just return what would happen

        Returns:
            list: List of dicts with processing results for each file
        """
        folder_path = Path(folder_path)
        if not folder_path.exists():
            raise ValueError(f"Folder does not exist: {folder_path}")

        if output_folder:
            output_folder = Path(output_folder)
            output_folder.mkdir(parents=True, exist_ok=True)

        results = []
        files = [f for f in folder_path.iterdir() if f.is_file()]
        supported_files = [f for f in files if self.file_processor.is_supported_file(f.name)]

        logger.info(f"Found {len(supported_files)} supported files out of {len(files)} total files")

        for file_path in supported_files:
            result = self.process_file(file_path, output_folder, dry_run)
            results.append(result)

        return results

    def process_file(self, file_path, output_folder=None, dry_run=False):
        """
        Process a single file: extract text, analyze with AI, and rename.

        Args:
            file_path: Path to the file
            output_folder: Optional output folder
            dry_run: If True, don't actually rename/move the file

        Returns:
            dict: Processing result with status, old name, new name, etc.
        """
        file_path = Path(file_path)
        result = {
            'original_path': str(file_path),
            'original_name': file_path.name,
            'status': 'pending',
            'error': None,
            'new_name': None,
            'new_path': None,
            'metadata': None
        }

        try:
            # Step 1: Extract text from file
            logger.info(f"Processing file: {file_path.name}")
            text = self.file_processor.extract_text(str(file_path))

            if not text:
                result['status'] = 'warning'
                result['error'] = 'No text could be extracted from file'
                logger.warning(f"No text extracted from {file_path.name}")
                # Continue anyway to let AI try with empty text

            # Step 2: Analyze content with AI
            metadata = self.ai_analyzer.analyze_content(text or "")
            result['metadata'] = metadata

            # Step 3: Generate new filename
            new_filename = self.generate_filename(
                metadata['date'],
                metadata['person_name'],
                metadata['issuer_name'],
                metadata['brief_summary'],
                file_path.suffix
            )
            result['new_name'] = new_filename

            # Step 4: Determine target path
            if output_folder:
                target_dir = Path(output_folder)
            else:
                target_dir = file_path.parent

            new_path = target_dir / new_filename

            # Handle filename conflicts
            if new_path.exists() and new_path != file_path:
                new_path = self._resolve_filename_conflict(new_path)
                result['new_name'] = new_path.name

            result['new_path'] = str(new_path)

            # Step 5: Rename or copy file
            if not dry_run:
                if output_folder:
                    shutil.copy2(file_path, new_path)
                    logger.info(f"Copied: {file_path.name} -> {new_path.name}")
                else:
                    file_path.rename(new_path)
                    logger.info(f"Renamed: {file_path.name} -> {new_path.name}")

            result['status'] = 'success'

        except Exception as e:
            result['status'] = 'error'
            result['error'] = str(e)
            logger.error(f"Error processing {file_path.name}: {str(e)}")

        return result

    def generate_filename(self, date, person_name, issuer_name, brief_summary, extension):
        """
        Generate filename in format: date-person.name-issuer.name-brief.summary.ext

        Args:
            date: Date string in YYYY-MM-DD format
            person_name: Person's name (with dots for spaces)
            issuer_name: Issuer/organization name (with dots for spaces)
            brief_summary: Brief summary (with dots for spaces)
            extension: File extension (including the dot)

        Returns:
            str: Generated filename
        """
        parts = [date, person_name, issuer_name, brief_summary]
        filename_base = '-'.join(parts)
        return f"{filename_base}{extension}"

    def _resolve_filename_conflict(self, file_path):
        """
        Resolve filename conflict by adding a counter.

        Args:
            file_path: Path object of the conflicting file

        Returns:
            Path: New path with counter added
        """
        counter = 1
        original_stem = file_path.stem
        extension = file_path.suffix
        parent = file_path.parent

        while file_path.exists():
            new_stem = f"{original_stem}_{counter}"
            file_path = parent / f"{new_stem}{extension}"
            counter += 1

        return file_path
