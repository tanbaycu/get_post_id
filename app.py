from flask import Flask, request, jsonify, render_template
import os
import uuid
from itsdangerous import URLSafeTimedSerializer
from get_id_post import get_post_id, get_facebook_uid
from collections import defaultdict
import time

app = Flask(__name__)

# Khởi tạo Signer cho Stateless Token (cần thiết cho Serverless như Vercel)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'tbc_default_secret_key_v1_xyz')
signer = URLSafeTimedSerializer(app.secret_key)

# Rate Limiter đơn giản không cần thư viện ngoài
# Giới hạn: 30 request mỗi phút mỗi IP cho API extract
# Giới hạn: 15 request mỗi phút mỗi IP cho API find_uid
_rate_store = defaultdict(list)

def _is_rate_limited(key: str, max_calls: int, window_sec: int = 60) -> bool:
    """Trả về True nếu vượt quá giới hạn rate limit theo IP+endpoint."""
    now = time.time()
    calls = _rate_store[key]
    # Xóa các request cũ hơn window thời gian
    calls[:] = [t for t in calls if now - t < window_sec]
    if len(calls) >= max_calls:
        return True
    calls.append(now)
    return False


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

@app.route('/find-uid')
def find_uid():
    user_agent = request.headers.get('User-Agent', '').lower()
    is_mobile = any(keyword in user_agent for keyword in ['android', 'iphone', 'ipad', 'mobile', 'webos'])
    if is_mobile:
        return render_template('find_uid_mobile.html')
    return render_template('find_uid.html')

@app.route('/api-docs')
def api_docs():
    return render_template('docs.html')

@app.route('/api/generate_token', methods=['POST'])
def generate_token():
    """
    API endpoint để sinh mã Token phục vụ test API trên Docs.
    Rate limit: 3 request/phút/IP để tránh spam RAM.
    """
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
    if _is_rate_limited(f"{client_ip}:gen_token", max_calls=3):
        return jsonify({'success': False, 'error': 'Quá nhiều yêu cầu cấp Token. Vui lòng thử lại sau 1 phút.'}), 429
    
    # Generate Stateless Token (30 ngày hêt hạn, salt chống brute-force)
    payload = {'access': 'public_api', 'uuid': uuid.uuid4().hex[:8]}
    new_token = signer.dumps(payload, salt='tbc-api-auth')
    return jsonify({'success': True, 'token': new_token})

@app.route('/api/extract', methods=['POST'])
def extract():
    """
    API endpoint để trích xuất FB ID từ URL.
    Rate limit: 30 request/phút/IP.
    """
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
    if _is_rate_limited(f"{client_ip}:extract", max_calls=30):
        return jsonify({'success': False, 'error': 'Quá nhiều yêu cầu. Vui lòng thử lại sau 1 phút.'}), 429

    # Xác thực token (Public Token hoặc Internal Origin Token)
    public_token = request.headers.get('X-API-Token')
    internal_token = request.headers.get('X-Origin-Token')
    
    valid_token = False
    if public_token:
        try:
            payload = signer.loads(public_token, salt='tbc-api-auth', max_age=30*24*3600)
            if payload.get('access') == 'public_api':
                valid_token = True
        except Exception:
            pass

    if internal_token != 'fb_extractor_v1_tanbaycu_secret_key' and not valid_token:
        return jsonify({'success': False, 'error': 'Access Denied: Missing or Invalid Token (Truy cập bị từ chối do thiếu hoặc sai token)'}), 401

    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({'success': False, 'error': 'Thiếu tham số url'}), 400
        
    url = data['url']
    post_id, method = get_post_id(url, cookie=None)
    
    if post_id:
        return jsonify({'success': True, 'post_id': post_id, 'method': method})
    else:
        return jsonify({'success': False, 'error': 'Không tìm thấy Post ID trong URL này.'})

@app.route('/api/find_uid', methods=['POST'])
def api_find_uid():
    """
    API endpoint để trích xuất FB UID (User/Page ID) từ profile URL.
    Rate limit: 15 request/phút/IP.
    """
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
    if _is_rate_limited(f"{client_ip}:find_uid", max_calls=15):
        return jsonify({'success': False, 'error': 'Quá nhiều yêu cầu. Vui lòng thử lại sau 1 phút.'}), 429

    # Xác thực token (Public Token hoặc Internal Origin Token)
    public_token = request.headers.get('X-API-Token')
    internal_token = request.headers.get('X-Origin-Token')
    
    valid_token = False
    if public_token:
        try:
            payload = signer.loads(public_token, salt='tbc-api-auth', max_age=30*24*3600)
            if payload.get('access') == 'public_api':
                valid_token = True
        except Exception:
            pass

    if internal_token != 'fb_extractor_v1_tanbaycu_secret_key' and not valid_token:
        return jsonify({'success': False, 'error': 'Access Denied: Missing or Invalid Token (Truy cập bị từ chối do thiếu hoặc sai token)'}), 401

    data = request.get_json()
    if not data or 'url' not in data:
        return jsonify({'success': False, 'error': 'Thiếu tham số url'}), 400
        
    url = data['url']
    uid, name, method = get_facebook_uid(url)
    
    if uid:
        return jsonify({'success': True, 'uid': uid, 'name': name, 'method': method})
    else:
        return jsonify({'success': False, 'error': 'Không tìm thấy UID cho trang cá nhân/page này.'})

if __name__ == '__main__':
    app.run(debug=True, port=3000)
