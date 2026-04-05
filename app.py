from flask import Flask, request, jsonify, render_template
import os
from get_id_post import get_post_id

app = Flask(__name__)

@app.route('/')
def index():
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
