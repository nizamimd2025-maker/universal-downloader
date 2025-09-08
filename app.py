from flask import Flask, render_template_string, request, send_file, jsonify
import yt_dlp
import os
import uuid
import threading

app = Flask(__name__)

# Store download progress
download_progress = {}

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>YouTube Video Downloader</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        
        body {
            background: linear-gradient(135deg, #1a2a6c, #b21f1f, #fdbb2d);
            min-height: 100vh;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 20px;
        }
        
        .container {
            background-color: rgba(255, 255, 255, 0.9);
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
            width: 90%;
            max-width: 600px;
            padding: 30px;
            text-align: center;
        }
        
        h1 {
            color: #1a2a6c;
            margin-bottom: 20px;
            font-size: 2.5rem;
        }
        
        .description {
            color: #555;
            margin-bottom: 30px;
            line-height: 1.6;
        }
        
        .input-group {
            margin-bottom: 25px;
            text-align: left;
        }
        
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #333;
        }
        
        input[type="url"] {
            width: 100%;
            padding: 15px;
            border: 2px solid #ddd;
            border-radius: 8px;
            font-size: 16px;
            transition: border-color 0.3s;
        }
        
        input[type="url"]:focus {
            border-color: #1a2a6c;
            outline: none;
        }
        
        .format-options {
            display: flex;
            gap: 15px;
            margin-bottom: 25px;
        }
        
        .format-option {
            flex: 1;
            text-align: center;
        }
        
        .format-btn {
            width: 100%;
            padding: 15px;
            border: 2px solid #ddd;
            border-radius: 8px;
            background-color: #f8f8f8;
            cursor: pointer;
            transition: all 0.3s;
            font-weight: 600;
        }
        
        .format-btn:hover {
            background-color: #e9e9e9;
        }
        
        .format-btn.selected {
            background-color: #1a2a6c;
            color: white;
            border-color: #1a2a6c;
        }
        
        .download-btn {
            background: linear-gradient(to right, #1a2a6c, #b21f1f);
            color: white;
            border: none;
            padding: 16px 32px;
            border-radius: 8px;
            font-size: 18px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.3s, box-shadow 0.3s;
            width: 100%;
            margin-bottom: 20px;
        }
        
        .download-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
        }
        
        .download-btn:active {
            transform: translateY(0);
        }
        
        .download-btn:disabled {
            background: #cccccc;
            cursor: not-allowed;
            transform: none;
            box-shadow: none;
        }
        
        .status {
            margin-top: 20px;
            padding: 15px;
            border-radius: 8px;
            display: none;
        }
        
        .status.success {
            background-color: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
            display: block;
        }
        
        .status.error {
            background-color: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
            display: block;
        }
        
        .status.info {
            background-color: #cce5ff;
            color: #004085;
            border: 1px solid #b8daff;
            display: block;
        }
        
        .loader {
            display: none;
            width: 50px;
            height: 50px;
            border: 5px solid #f3f3f3;
            border-top: 5px solid #1a2a6c;
            border-radius: 50%;
            margin: 20px auto;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .progress-container {
            width: 100%;
            background: #e0e0e0;
            height: 20px;
            border-radius: 10px;
            margin: 20px 0;
            overflow: hidden;
            display: none;
        }
        
        .progress-bar {
            height: 100%;
            background: linear-gradient(to right, #1a2a6c, #b21f1f);
            width: 0%;
            transition: width 0.3s ease;
        }
        
        .progress-text {
            margin-top: 10px;
            font-size: 14px;
            color: #555;
        }
        
        .download-link {
            display: inline-block;
            margin-top: 15px;
            padding: 12px 25px;
            background: linear-gradient(to right, #1a2a6c, #b21f1f);
            color: white;
            text-decoration: none;
            border-radius: 8px;
            font-weight: 600;
            transition: transform 0.2s;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
        }
        
        .download-link:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 8px rgba(0, 0, 0, 0.3);
        }
        
        .instructions {
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            margin-top: 30px;
            text-align: left;
        }
        
        .instructions h3 {
            color: #1a2a6c;
            margin-bottom: 15px;
        }
        
        .instructions ol {
            padding-left: 20px;
        }
        
        .instructions li {
            margin-bottom: 10px;
            line-height: 1.5;
        }
        
        footer {
            margin-top: 30px;
            color: #666;
            font-size: 14px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>YouTube Video Downloader</h1>
        <p class="description">Download your favorite YouTube videos in MP4 or MP3 format</p>
        
        <div class="input-group">
            <label for="url">YouTube URL:</label>
            <input type="url" id="url" placeholder="Paste YouTube video link here" required>
        </div>
        
        <div class="format-options">
            <div class="format-option">
                <button type="button" class="format-btn" data-format="mp4">MP4 Video (720p)</button>
            </div>
            <div class="format-option">
                <button type="button" class="format-btn" data-format="mp3">MP3 Audio</button>
            </div>
        </div>
        
        <button id="download-btn" class="download-btn" disabled>Download</button>
        
        <div class="progress-container" id="progressContainer">
            <div class="progress-bar" id="progressBar"></div>
        </div>
        <div class="progress-text" id="progressText">0%</div>
        
        <div class="loader" id="loader"></div>
        
        <div class="status" id="status"></div>
        
        <a href="#" class="download-link" id="downloadLink" style="display:none;">Download Your File</a>
        
        <div class="instructions">
            <h3>How to use:</h3>
            <ol>
                <li>Copy the URL of the YouTube video you want to download</li>
                <li>Paste the URL in the input field above</li>
                <li>Select your preferred format (MP4 video or MP3 audio)</li>
                <li>Click the Download button</li>
                <li>Wait for the download to begin (may take a few moments for longer videos)</li>
            </ol>
        </div>
        
        <footer>
            <p>Note: This service is for personal use only. Please respect copyright laws.</p>
        </footer>
    </div>

    <script>
        document.addEventListener('DOMContentLoaded', function() {
            const urlInput = document.getElementById('url');
            const formatButtons = document.querySelectorAll('.format-btn');
            const downloadBtn = document.getElementById('download-btn');
            const loader = document.getElementById('loader');
            const statusDiv = document.getElementById('status');
            const progressContainer = document.getElementById('progressContainer');
            const progressBar = document.getElementById('progressBar');
            const progressText = document.getElementById('progressText');
            const downloadLink = document.getElementById('downloadLink');
            
            let selectedFormat = null;
            let downloadId = null;
            
            // Format selection
            formatButtons.forEach(button => {
                button.addEventListener('click', function() {
                    formatButtons.forEach(btn => btn.classList.remove('selected'));
                    this.classList.add('selected');
                    selectedFormat = this.getAttribute('data-format');
                    updateDownloadButtonState();
                });
            });
            
            // Update download button state based on inputs
            function updateDownloadButtonState() {
                downloadBtn.disabled = !(urlInput.value && selectedFormat);
            }
            
            urlInput.addEventListener('input', updateDownloadButtonState);
            
            // Download function
            downloadBtn.addEventListener('click', async function() {
                const url = urlInput.value;
                
                // Basic URL validation
                if (!isValidYouTubeUrl(url)) {
                    showStatus('Please enter a valid YouTube URL', 'error');
                    return;
                }
                
                if (!selectedFormat) {
                    showStatus('Please select a format', 'error');
                    return;
                }
                
                // Show loading state
                loader.style.display = 'block';
                progressContainer.style.display = 'block';
                downloadBtn.disabled = true;
                statusDiv.className = 'status';
                downloadLink.style.display = 'none';
                
                // Generate a unique download ID
                downloadId = Date.now().toString();
                
                try {
                    const response = await fetch('/download', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                        },
                        body: JSON.stringify({
                            url: url,
                            format: selectedFormat,
                            download_id: downloadId
                        })
                    });
                    
                    const data = await response.json();
                    
                    if (data.success) {
                        // Start polling for progress
                        pollProgress();
                    } else {
                        throw new Error(data.error || 'Unknown error occurred');
                    }
                    
                } catch (error) {
                    showStatus('Error: ' + error.message, 'error');
                    loader.style.display = 'none';
                    progressContainer.style.display = 'none';
                    downloadBtn.disabled = false;
                }
            });
            
            // Poll for progress updates
            function pollProgress() {
                const progressInterval = setInterval(async () => {
                    try {
                        const response = await fetch('/progress/' + downloadId);
                        const data = await response.json();
                        
                        if (data.progress !== undefined) {
                            const progress = data.progress;
                            progressBar.style.width = progress + '%';
                            progressText.textContent = progress.toFixed(1) + '%';
                            showStatus(data.status || 'Downloading...', 'info');
                        }
                        
                        if (data.completed) {
                            clearInterval(progressInterval);
                            loader.style.display = 'none';
                            
                            if (data.error) {
                                showStatus('Error: ' + data.error, 'error');
                                downloadBtn.disabled = false;
                            } else {
                                showStatus('Download completed successfully!', 'success');
                                downloadLink.href = '/download_file/' + downloadId;
                                downloadLink.style.display = 'inline-block';
                                downloadLink.textContent = `Download ${selectedFormat.toUpperCase()}`;
                            }
                        }
                    } catch (error) {
                        console.error('Error polling progress:', error);
                    }
                }, 1000);
            }
            
            // Function to show status messages
            function showStatus(message, type) {
                statusDiv.textContent = message;
                statusDiv.className = 'status ' + type;
            }
            
            // Basic YouTube URL validation
            function isValidYouTubeUrl(url) {
                const pattern = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.?be)\/.+$/;
                return pattern.test(url);
            }
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_PAGE)

@app.route('/download', methods=['POST'])
def download():
    try:
        data = request.get_json()
        url = data['url']
        format_type = data['format']
        download_id = data['download_id']
        
        # Create downloads directory if it doesn't exist
        os.makedirs("downloads", exist_ok=True)
        
        # Initialize progress
        download_progress[download_id] = {
            'progress': 0,
            'status': 'Starting download...',
            'completed': False
        }
        
        # Set up yt-dlp options based on format
        if format_type == 'mp3':
            filename = f"{download_id}.mp3"
            output_path = f"downloads/{filename}"
            
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': output_path.replace('.mp3', '.%(ext)s'),
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'progress_hooks': [lambda d: progress_hook(d, download_id)],
                'quiet': True,
            }
        else:
            filename = f"{download_id}.mp4"
            output_path = f"downloads/{filename}"
            
            ydl_opts = {
                'format': 'best[height<=720][ext=mp4]',  # Limit to 720p for faster processing
                'outtmpl': output_path,
                'progress_hooks': [lambda d: progress_hook(d, download_id)],
                'merge_output_format': 'mp4',
                'quiet': True,
            }

        # Download in a thread to avoid blocking
        def download_thread():
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                download_progress[download_id]['completed'] = True
                download_progress[download_id]['status'] = 'Download completed!'
            except Exception as e:
                download_progress[download_id]['error'] = str(e)
                download_progress[download_id]['completed'] = True

        thread = threading.Thread(target=download_thread)
        thread.start()
        
        return jsonify({
            'success': True,
            'download_id': download_id
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/progress/<download_id>')
def progress(download_id):
    if download_id in download_progress:
        return jsonify(download_progress[download_id])
    return jsonify({'error': 'Download ID not found'})

@app.route('/download_file/<download_id>')
def download_file(download_id):
    try:
        # Try to find the file with any extension
        for ext in ['.mp4', '.mp3', '.webm', '.m4a']:
            filename = f"{download_id}{ext}"
            filepath = os.path.join("downloads", filename)
            if os.path.exists(filepath):
                # Determine the correct download filename
                if ext in ['.mp3', '.m4a']:
                    download_filename = f"quicksave_audio_{download_id}.mp3"
                else:
                    download_filename = f"quicksave_video_{download_id}.mp4"
                    
                return send_file(filepath, as_attachment=True, download_name=download_filename)
        
        return "File not found", 404
    except Exception as e:
        return str(e), 500

def progress_hook(d, download_id):
    if d['status'] == 'downloading':
        # Calculate percentage
        if '_percent_str' in d:
            percent_str = d['_percent_str'].strip().rstrip('%')
            try:
                percent = float(percent_str)
                download_progress[download_id]['progress'] = percent
                download_progress[download_id]['status'] = f'Downloading... {percent:.1f}%'
            except:
                pass
    elif d['status'] == 'finished':
        download_progress[download_id]['progress'] = 100
        download_progress[download_id]['status'] = 'Processing...'

if __name__ == '__main__':
    os.makedirs("downloads", exist_ok=True)
    app.run(debug=True, host='0.0.0.0', port=5000)