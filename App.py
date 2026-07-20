from flask import Flask, render_template, request, redirect, url_for, flash
import boto3
from botocore.exceptions import ClientError
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'  # Change this to a random secret key

# AWS S3 Configuration
AWS_ACCESS_KEY_ID = 'AKIAQ3EGWVBYMGGF4WG4'
AWS_SECRET_ACCESS_KEY = 'sZ608ArL78hYYqrr6EGNXB0pm/v/Xs4s+C9nnUnZ'
AWS_REGION = 'us-east-1'
S3_BUCKET_NAME = 'amzn-uploadfiletask'

# File upload configuration
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'zip'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB max file size

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def upload_file_to_s3(file, bucket_name, object_name=None):
    """Upload a file to an S3 bucket"""
    if object_name is None:
        object_name = file.filename

    # Check if AWS credentials are configured
    if not AWS_ACCESS_KEY_ID or not AWS_SECRET_ACCESS_KEY:
        return False, "AWS credentials are not configured. Please set environment variables."
    
    if not bucket_name:
        return False, "S3 bucket name is not configured. Please set S3_BUCKET_NAME environment variable."

    # Create S3 client
    try:
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
    except Exception as e:
        return False, f"Failed to create S3 client: {str(e)}"

    try:
        s3_client.upload_fileobj(
            file,
            bucket_name,
            object_name,
            ExtraArgs={'ACL': 'private'}  # Change to 'public-read' if needed
        )
        return True, f"File '{object_name}' uploaded successfully to S3 bucket '{bucket_name}'"
    except ClientError as e:
        error_code = e.response['Error']['Code']
        error_message = e.response['Error']['Message']
        return False, f"AWS Error ({error_code}): {error_message}"
    except Exception as e:
        return False, f"Unexpected error: {str(e)}"

@app.route('/')
def index():
    # Show configuration status
    config_status = {
        'aws_key': 'Set' if AWS_ACCESS_KEY_ID else 'Not Set',
        'aws_secret': 'Set' if AWS_SECRET_ACCESS_KEY else 'Not Set',
        'region': AWS_REGION,
        'bucket': S3_BUCKET_NAME if S3_BUCKET_NAME else 'Not Set'
    }
    print(f"Configuration Status: {config_status}")
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    # Check if the post request has the file part
    if 'file' not in request.files:
        flash('No file part in the request', 'error')
        print("Error: No file part in request")
        return redirect(url_for('index'))
    
    file = request.files['file']
    
    # Check if user selected a file
    if file.filename == '':
        flash('No file selected', 'error')
        print("Error: No file selected")
        return redirect(url_for('index'))
    
    print(f"File received: {file.filename}")
    
    # Check if file is allowed
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        print(f"Secure filename: {filename}")
        
        # Check file size
        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        print(f"File size: {file_size} bytes")
        
        if file_size > MAX_FILE_SIZE:
            flash('File size exceeds maximum limit (16MB)', 'error')
            print("Error: File too large")
            return redirect(url_for('index'))
        
        # Upload to S3
        print(f"Attempting to upload to S3...")
        success, message = upload_file_to_s3(file, S3_BUCKET_NAME, filename)
        
        print(f"Upload result - Success: {success}, Message: {message}")
        
        if success:
            flash(message, 'success')
        else:
            flash(message, 'error')
    else:
        flash('File type not allowed. Allowed types: ' + ', '.join(ALLOWED_EXTENSIONS), 'error')
        print(f"Error: File type not allowed - {file.filename}")
    
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("=" * 50)
    print("Flask S3 Upload Application Starting...")
    print("=" * 50)
    print(f"AWS Access Key ID: {'Set' if AWS_ACCESS_KEY_ID else 'NOT SET'}")
    print(f"AWS Secret Key: {'Set' if AWS_SECRET_ACCESS_KEY else 'NOT SET'}")
    print(f"AWS Region: {AWS_REGION}")
    print(f"S3 Bucket Name: {S3_BUCKET_NAME if S3_BUCKET_NAME else 'NOT SET'}")
    print("=" * 50)
    app.run(debug=True)
