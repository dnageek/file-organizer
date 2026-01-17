"""
Flask web application for File Organizer.
"""
import os
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from pathlib import Path
from dotenv import load_dotenv
from file_organizer import FileOrganizer
from path_utils import normalize_path, format_path_for_display, is_wsl
import logging
import tempfile
import shutil

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, static_folder='static')
CORS(app)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['PROCESSED_FOLDER'] = 'processed'

# Create necessary folders
Path(app.config['UPLOAD_FOLDER']).mkdir(exist_ok=True)
Path(app.config['PROCESSED_FOLDER']).mkdir(exist_ok=True)

# Initialize file organizer
try:
    file_organizer = FileOrganizer(api_key=os.getenv('OPENAI_API_KEY'))
    logger.info("File organizer initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize file organizer: {e}")
    file_organizer = None


@app.route('/')
def index():
    """Serve the main web interface."""
    return send_from_directory('static', 'index.html')


@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'organizer_ready': file_organizer is not None
    })


@app.route('/api/upload', methods=['POST'])
def upload_files():
    """
    Upload files for processing.
    Accepts multiple files via multipart/form-data.
    """
    if not file_organizer:
        return jsonify({'error': 'File organizer not initialized. Check OpenAI API key.'}), 500

    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400

    files = request.files.getlist('files')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': 'No files selected'}), 400

    # Create a unique session folder for this upload batch
    session_id = os.urandom(8).hex()
    session_upload_folder = Path(app.config['UPLOAD_FOLDER']) / session_id
    session_processed_folder = Path(app.config['PROCESSED_FOLDER']) / session_id
    session_upload_folder.mkdir(parents=True, exist_ok=True)
    session_processed_folder.mkdir(parents=True, exist_ok=True)

    uploaded_files = []

    # Save uploaded files
    for file in files:
        if file and file.filename:
            filename = secure_filename(file.filename)
            file_path = session_upload_folder / filename
            file.save(str(file_path))
            uploaded_files.append(str(file_path))
            logger.info(f"Uploaded file: {filename}")

    return jsonify({
        'message': f'Successfully uploaded {len(uploaded_files)} files',
        'session_id': session_id,
        'file_count': len(uploaded_files)
    })


@app.route('/api/process', methods=['POST'])
def process_files():
    """
    Process uploaded files.
    Expects JSON: { "session_id": "...", "dry_run": false }
    """
    if not file_organizer:
        return jsonify({'error': 'File organizer not initialized. Check OpenAI API key.'}), 500

    data = request.get_json()
    if not data or 'session_id' not in data:
        return jsonify({'error': 'session_id is required'}), 400

    session_id = data['session_id']
    dry_run = data.get('dry_run', False)

    session_upload_folder = Path(app.config['UPLOAD_FOLDER']) / session_id
    session_processed_folder = Path(app.config['PROCESSED_FOLDER']) / session_id

    if not session_upload_folder.exists():
        return jsonify({'error': 'Invalid session_id or files not found'}), 404

    try:
        # Process all files in the session folder
        results = file_organizer.process_folder(
            folder_path=str(session_upload_folder),
            output_folder=str(session_processed_folder) if not dry_run else None,
            dry_run=dry_run
        )

        # Calculate statistics
        success_count = sum(1 for r in results if r['status'] == 'success')
        error_count = sum(1 for r in results if r['status'] == 'error')
        warning_count = sum(1 for r in results if r['status'] == 'warning')

        response = {
            'message': 'Processing completed',
            'session_id': session_id,
            'output_folder': str(session_processed_folder) if not dry_run else None,
            'dry_run': dry_run,
            'total_files': len(results),
            'success': success_count,
            'errors': error_count,
            'warnings': warning_count,
            'results': results
        }

        logger.info(f"Processed {len(results)} files: {success_count} success, {error_count} errors")

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error processing files: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/process-local', methods=['POST'])
def process_local_folder():
    """
    Process files from a local folder path.
    Expects JSON: { "folder_path": "...", "output_folder": "...", "dry_run": false }
    """
    if not file_organizer:
        return jsonify({'error': 'File organizer not initialized. Check OpenAI API key.'}), 500

    data = request.get_json()
    if not data or 'folder_path' not in data:
        return jsonify({'error': 'folder_path is required'}), 400

    folder_path = data['folder_path']
    output_folder = data.get('output_folder')
    dry_run = data.get('dry_run', False)

    # Normalize paths (handles Windows paths in WSL)
    folder_path = normalize_path(folder_path)
    if output_folder:
        output_folder = normalize_path(output_folder)

    logger.info(f"Processing folder: {format_path_for_display(data['folder_path'])}")

    if not os.path.exists(folder_path):
        error_msg = f'Folder does not exist: {folder_path}'
        if is_wsl():
            error_msg += '\n\nTip: In WSL, use paths like /mnt/c/Users/... instead of C:\\Users\\...'
        return jsonify({'error': error_msg}), 404

    try:
        results = file_organizer.process_folder(
            folder_path=folder_path,
            output_folder=output_folder,
            dry_run=dry_run
        )

        success_count = sum(1 for r in results if r['status'] == 'success')
        error_count = sum(1 for r in results if r['status'] == 'error')
        warning_count = sum(1 for r in results if r['status'] == 'warning')

        response = {
            'message': 'Processing completed',
            'folder_path': folder_path,
            'output_folder': output_folder,
            'dry_run': dry_run,
            'total_files': len(results),
            'success': success_count,
            'errors': error_count,
            'warnings': warning_count,
            'results': results
        }

        logger.info(f"Processed local folder: {success_count} success, {error_count} errors")

        return jsonify(response)

    except Exception as e:
        logger.error(f"Error processing local folder: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/browse-folder', methods=['POST'])
def browse_folder():
    """
    Browse folder contents for folder picker.
    Expects JSON: { "path": "..." }
    Returns list of subdirectories and quick access shortcuts.
    """
    data = request.get_json()
    path = data.get('path', '')

    # Default starting paths based on platform
    if not path:
        if is_wsl():
            path = '/mnt/c/Users'
        else:
            path = os.path.expanduser('~')

    # Normalize path
    path = normalize_path(path) if path else os.path.expanduser('~')

    try:
        # Security check: ensure path exists and is a directory
        if not os.path.exists(path):
            return jsonify({'error': 'Path does not exist'}), 404

        if not os.path.isdir(path):
            return jsonify({'error': 'Path is not a directory'}), 400

        # Get parent directory
        parent = os.path.dirname(path) if path != '/' else None

        # List directories
        items = []
        try:
            entries = os.listdir(path)
            for entry in sorted(entries):
                entry_path = os.path.join(path, entry)
                try:
                    if os.path.isdir(entry_path):
                        # Check if we have read permission
                        if os.access(entry_path, os.R_OK):
                            items.append({
                                'name': entry,
                                'path': entry_path,
                                'type': 'directory'
                            })
                except PermissionError:
                    continue
        except PermissionError:
            return jsonify({'error': 'Permission denied'}), 403

        # Get quick access shortcuts
        shortcuts = get_quick_access_shortcuts()

        return jsonify({
            'current_path': path,
            'parent_path': parent,
            'items': items,
            'shortcuts': shortcuts
        })

    except Exception as e:
        logger.error(f"Error browsing folder: {str(e)}")
        return jsonify({'error': str(e)}), 500


def get_quick_access_shortcuts():
    """Get quick access shortcuts for common locations."""
    shortcuts = []

    if is_wsl():
        # Common Windows locations accessible from WSL
        username = os.environ.get('USER', 'sohut')

        # Try to detect Windows username
        try:
            users_dir = '/mnt/c/Users'
            if os.path.exists(users_dir):
                user_folders = [d for d in os.listdir(users_dir)
                               if os.path.isdir(os.path.join(users_dir, d))
                               and d not in ['Public', 'Default', 'All Users']]
                if user_folders:
                    # Use the first non-system user or try to match current user
                    win_username = user_folders[0]
                    for folder in user_folders:
                        if folder.lower() == username.lower():
                            win_username = folder
                            break

                    common_paths = {
                        'Desktop': f'/mnt/c/Users/{win_username}/Desktop',
                        'Documents': f'/mnt/c/Users/{win_username}/Documents',
                        'Downloads': f'/mnt/c/Users/{win_username}/Downloads',
                        'Pictures': f'/mnt/c/Users/{win_username}/Pictures',
                        'Dropbox': f'/mnt/c/Users/{win_username}/Dropbox',
                        'OneDrive': f'/mnt/c/Users/{win_username}/OneDrive',
                        'Home': f'/mnt/c/Users/{win_username}',
                        'C: Drive': '/mnt/c',
                    }

                    for name, path in common_paths.items():
                        if os.path.exists(path) and os.access(path, os.R_OK):
                            shortcuts.append({
                                'name': name,
                                'path': path,
                                'icon': '⭐'
                            })
        except Exception as e:
            logger.error(f"Error getting shortcuts: {e}")
    else:
        # Unix/Linux shortcuts
        home = os.path.expanduser('~')
        common_paths = {
            'Home': home,
            'Desktop': os.path.join(home, 'Desktop'),
            'Documents': os.path.join(home, 'Documents'),
            'Downloads': os.path.join(home, 'Downloads'),
            'Pictures': os.path.join(home, 'Pictures'),
        }

        for name, path in common_paths.items():
            if os.path.exists(path) and os.access(path, os.R_OK):
                shortcuts.append({
                    'name': name,
                    'path': path,
                    'icon': '⭐'
                })

    return shortcuts


@app.route('/api/accept-rename', methods=['POST'])
def accept_rename():
    """
    Accept and apply a single file rename from preview.
    Expects JSON: { "original_path": "...", "new_name": "..." }
    """
    if not file_organizer:
        return jsonify({'error': 'File organizer not initialized. Check OpenAI API key.'}), 500

    data = request.get_json()
    if not data or 'original_path' not in data or 'new_name' not in data:
        return jsonify({'error': 'original_path and new_name are required'}), 400

    original_path = data['original_path']
    new_name = data['new_name']
    output_folder = data.get('output_folder')

    # Normalize paths
    original_path = normalize_path(original_path)
    if output_folder:
        output_folder = normalize_path(output_folder)

    try:
        from pathlib import Path

        original_file = Path(original_path)

        if not original_file.exists():
            return jsonify({'error': f'File does not exist: {original_path}'}), 404

        # Determine target directory
        if output_folder:
            target_dir = Path(output_folder)
            target_dir.mkdir(parents=True, exist_ok=True)
        else:
            target_dir = original_file.parent

        new_path = target_dir / new_name

        # Handle filename conflicts
        if new_path.exists() and new_path != original_file:
            counter = 1
            stem = new_path.stem
            extension = new_path.suffix
            while new_path.exists():
                new_stem = f"{stem}_{counter}"
                new_path = target_dir / f"{new_stem}{extension}"
                counter += 1
            new_name = new_path.name

        # Perform the rename/copy
        if output_folder:
            shutil.copy2(original_file, new_path)
            logger.info(f"Copied: {original_file.name} -> {new_path.name}")
            action = 'copied'
        else:
            original_file.rename(new_path)
            logger.info(f"Renamed: {original_file.name} -> {new_path.name}")
            action = 'renamed'

        return jsonify({
            'status': 'success',
            'action': action,
            'new_path': str(new_path),
            'new_name': new_name
        })

    except Exception as e:
        logger.error(f"Error renaming file: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/cleanup', methods=['POST'])
def cleanup_session():
    """
    Clean up session files.
    Expects JSON: { "session_id": "..." }
    """
    data = request.get_json()
    if not data or 'session_id' not in data:
        return jsonify({'error': 'session_id is required'}), 400

    session_id = data['session_id']

    try:
        session_upload_folder = Path(app.config['UPLOAD_FOLDER']) / session_id
        session_processed_folder = Path(app.config['PROCESSED_FOLDER']) / session_id

        if session_upload_folder.exists():
            shutil.rmtree(session_upload_folder)

        if session_processed_folder.exists():
            shutil.rmtree(session_processed_folder)

        return jsonify({'message': 'Session cleaned up successfully'})

    except Exception as e:
        logger.error(f"Error cleaning up session: {str(e)}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
