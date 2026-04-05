from flask import Flask, request, jsonify, render_template
import os
from get_id_post import get_post_id

app = Flask(__name__)

@app.route('/')
def index():
    user_agent = request.headers.get('User-Agent', '').lower()
    is_mobile = any(keyword in user_agent for keyword in ['android', 'iphone', 'ipad', 'mobile', 'webos'])
    if is_mobile:
        return render_template('mobile.html')
    return render_template('index.html')

@app.route('/batch')
def batch():
    return render_template('batch.html')

@app.route('/api-docs')
def api_docs():
    return render_template('docs.html')

@app.route('/api/extract', methods=['POST'])
def extract():
    """
    API endpoint để trích xuất FB ID từ URL
    """
    # Khóa bảo mật Authentication (Author) chặn abuse
    auth_token = request.headers.get('X-Origin-Token')
    if auth_token != 'fb_extractor_v1_tanbaycu_secret_key':
        return jsonify({'success': False, 'error': 'Access Denied: Unregistered API Call'}), 403

    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({'success': False, 'error': 'Thiếu tham số url'}), 400
        
    url = data['url']
    post_id, method = get_post_id(url, cookie=None)
    
    if post_id:
        return jsonify({
            'success': True,
            'post_id': post_id,
            'method': method
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Không tìm thấy Post ID trong URL này.'
        })

if __name__ == '__main__':
    app.run(debug=True, port=3000)
