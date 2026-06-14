from flask import Flask, request, jsonify
import os
import uuid

app = Flask(__name__)
UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "./storage")

# Ensure the physical storage directory exists inside the container
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/api/upload', methods=['POST'])
def upload_file():
    # Validation: Check if a file was actually sent in the request
    if 'file' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    if file:
        # Generate a unique tracking ID (replicates Documentum's i_contents_id logic)
        content_id = str(uuid.uuid4())
        
        # Keep the original file extension (e.g., .pdf, .png)
        ext = os.path.splitext(file.filename)[1]
        secure_filename = f"{content_id}{ext}"
        
        # Save the file to our storage volume path
        file_path = os.path.join(UPLOAD_FOLDER, secure_filename)
        file.save(file_path)

        return jsonify({
            "status": "success",
            "message": "File successfully written to content storage area",
            "i_contents_id": content_id,
            "saved_as": secure_filename
        }), 201

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)