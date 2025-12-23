from flask import Flask, request, jsonify, session, render_template
from functools import wraps
import requests
import os
from datetime import timedelta
import re
import json
from urllib.parse import urlparse, parse_qs

try:
    from config import ROBLOX_COOKIE, DEFAULT_GAME_LINK, PRIVATE_SERVER_LINK, AUTO_JOIN_ON_STARTUP, KEEP_ALIVE_INTERVAL
except ImportError:
    ROBLOX_COOKIE = ""
    DEFAULT_GAME_LINK = ""
    PRIVATE_SERVER_LINK = ""
    AUTO_JOIN_ON_STARTUP = False
    KEEP_ALIVE_INTERVAL = 120

import threading
import time

app = Flask(__name__, template_folder='templates')
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SESSION_COOKIE_SECURE'] = True
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

# Global state
server_join_status = {
    'authenticated': False,
    'username': None,
    'in_server': False,
    'server_link': None,
    'last_update': None,
    'status_message': 'Initializing...'
}

ROBLOX_API_URL = 'https://users.roblox.com/v1/users/authenticated'


class RobloxAuthManager:
    @staticmethod
    def verify_roblox_cookie(cookie_value):
        """Verify Roblox .ROBLOSECURITY cookie and get user info"""
        try:
            headers = {
                'Cookie': f'.ROBLOSECURITY={cookie_value}',
                'User-Agent': 'Mozilla/5.0'
            }
            response = requests.get(ROBLOX_API_URL, headers=headers, timeout=5)
            
            if response.status_code == 200:
                user_data = response.json()
                return True, user_data
            else:
                return False, {'error': 'Invalid or expired cookie'}
        except Exception as e:
            return False, {'error': str(e)}

    @staticmethod
    def get_user_info(user_id):
        """Get Roblox user info by ID"""
        try:
            url = f'https://users.roblox.com/v1/users/{user_id}'
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            return None

    @staticmethod
    def extract_game_id(game_link):
        """Extract game ID from various Roblox game link formats"""
        try:
            # Format: https://www.roblox.com/games/12345678
            match = re.search(r'/games/(\d+)', game_link)
            if match:
                return match.group(1)
            
            # Format: https://roblox.com/games/12345678/game-name
            match = re.search(r'/games/(\d+)/', game_link)
            if match:
                return match.group(1)
            
            # Direct game ID
            if game_link.isdigit():
                return game_link
            
            return None
        except Exception as e:
            return None
    
    @staticmethod
    def extract_share_code(private_server_link):
        """Extract share code from private server link"""
        try:
            # Format: https://www.roblox.com/share?code=XXXXX&type=Server
            match = re.search(r'code=([a-f0-9]+)', private_server_link)
            if match:
                return match.group(1)
            return None
        except Exception as e:
            return None
    
    @staticmethod
    def is_private_server_link(link):
        """Check if link is a private server link"""
        return 'roblox.com/share' in link and 'code=' in link

    @staticmethod
    def join_game(cookie_value, game_id):
        """Join a Roblox game server"""
        try:
            headers = {
                'Cookie': f'.ROBLOSECURITY={cookie_value}',
                'User-Agent': 'Mozilla/5.0',
                'Referer': f'https://www.roblox.com/games/{game_id}'
            }
            
            # Get game info
            game_url = f'https://games.roblox.com/v1/games?universeIds={game_id}'
            game_response = requests.get(game_url, headers=headers, timeout=5)
            
            if game_response.status_code != 200:
                return False, {'error': 'Could not fetch game info'}
            
            game_data = game_response.json()
            if not game_data.get('data'):
                return False, {'error': 'Game not found'}
            
            game_info = game_data['data'][0]
            universe_id = game_info.get('id')
            
            # Get server list
            servers_url = f'https://games.roblox.com/v1/games/{universe_id}/servers/0?sortOrder=Asc&limit=100'
            servers_response = requests.get(servers_url, headers=headers, timeout=5)
            
            if servers_response.status_code == 200:
                servers_data = servers_response.json()
                servers = servers_data.get('data', [])
                
                return True, {
                    'game_id': game_id,
                    'universe_id': universe_id,
                    'game_name': game_info.get('name'),
                    'available_servers': len(servers),
                    'message': f'Game found. {len(servers)} servers available',
                    'servers': servers[:5] if servers else []
                }
            else:
                return True, {
                    'game_id': game_id,
                    'universe_id': universe_id,
                    'game_name': game_info.get('name'),
                    'message': 'Game found, join link generated',
                    'join_url': f'https://www.roblox.com/games/{game_id}'
                }
                
        except Exception as e:
            return False, {'error': str(e)}


def require_roblox_auth(f):
    """Decorator to require Roblox authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'roblox_user' not in session:
            return jsonify({'error': 'Not authenticated'}), 401
        return f(*args, **kwargs)
    return decorated_function


@app.route('/')
def home():
    """Home page - web UI for auto joining"""
    # Auto-authenticate if cookie is hardcoded
    if ROBLOX_COOKIE and ROBLOX_COOKIE != "YOUR_ROBLOSECURITY_COOKIE_HERE":
        if 'roblox_user' not in session:
            is_valid, user_data = RobloxAuthManager.verify_roblox_cookie(ROBLOX_COOKIE)
            if is_valid:
                session.permanent = True
                session['roblox_user'] = {
                    'id': user_data.get('id'),
                    'username': user_data.get('name'),
                    'display_name': user_data.get('displayName'),
                    'cookie': ROBLOX_COOKIE
                }
                server_join_status['authenticated'] = True
                server_join_status['username'] = user_data.get('name')
    
    return render_template('index.html')


@app.route('/connect', methods=['POST'])
def connect_roblox():
    """Connect Roblox account using .ROBLOSECURITY cookie"""
    data = request.get_json()
    
    if not data or 'cookie' not in data:
        return jsonify({'error': 'Missing .ROBLOSECURITY cookie in request body'}), 400
    
    cookie_value = data.get('cookie', '').strip()
    
    if not cookie_value:
        return jsonify({'error': 'Cookie value cannot be empty'}), 400
    
    # Verify the cookie with Roblox
    is_valid, user_data = RobloxAuthManager.verify_roblox_cookie(cookie_value)
    
    if not is_valid:
        return jsonify({'error': 'Invalid or expired Roblox cookie', 'details': user_data}), 401
    
    # Store user info in session
    session.permanent = True
    session['roblox_user'] = {
        'id': user_data.get('id'),
        'username': user_data.get('name'),
        'display_name': user_data.get('displayName'),
        'cookie': cookie_value  # Store for internal use only
    }
    
    return jsonify({
        'success': True,
        'message': 'Successfully connected to Roblox account',
        'user': session['roblox_user']
    }), 200


@app.route('/user', methods=['GET'])
@require_roblox_auth
def get_user():
    """Get authenticated user's info"""
    user = session.get('roblox_user')
    if not user:
        return jsonify({'error': 'User session not found'}), 401
    user_info = RobloxAuthManager.get_user_info(user['id'])
    
    if user_info:
        return jsonify({
            'session_user': user,
            'detailed_info': user_info
        }), 200
    else:
        return jsonify({'error': 'Could not fetch user details'}), 500


@app.route('/join', methods=['POST'])
@require_roblox_auth
def join_game():
    """Automatically join a Roblox game server or private server"""
    data = request.get_json()
    
    if not data or 'game_link' not in data:
        return jsonify({
            'error': 'Missing game_link in request body',
            'example': {
                'game_link': 'https://www.roblox.com/games/123456789',
                'or_private_server': 'https://www.roblox.com/share?code=abc123&type=Server'
            }
        }), 400
    
    game_link = data.get('game_link', '').strip()
    
    if not game_link:
        return jsonify({'error': 'Game link cannot be empty'}), 400
    
    # Get the stored cookie
    user = session.get('roblox_user')
    if not user or 'cookie' not in user:
        return jsonify({'error': 'User session not found or cookie missing'}), 401
    
    # Check if it's a private server link
    if RobloxAuthManager.is_private_server_link(game_link):
        share_code = RobloxAuthManager.extract_share_code(game_link)
        if not share_code:
            return jsonify({'error': 'Invalid private server link. Could not extract share code.'}), 400
        
        return jsonify({
            'user_id': user['id'],
            'username': user['username'],
            'game_info': {
                'type': 'private_server',
                'share_code': share_code,
                'join_url': game_link,
                'message': 'Private server link detected. Redirecting...'
            },
            'join_instructions': 'Joining private server...'
        }), 200
    
    # Regular game link
    game_id = RobloxAuthManager.extract_game_id(game_link)
    
    if not game_id:
        return jsonify({'error': 'Invalid game link format. Expected: https://www.roblox.com/games/GAMEID or private server link'}), 400
    
    # Try to join the game
    is_success, join_info = RobloxAuthManager.join_game(user['cookie'], game_id)
    
    return jsonify({
        'user_id': user['id'],
        'username': user['username'],
        'game_info': join_info,
        'join_instructions': 'Click the join_url to enter the game server'
    }), 200 if is_success else 400


@app.route('/disconnect', methods=['POST'])
@require_roblox_auth
def disconnect_roblox():
    """Disconnect Roblox account"""
    session.clear()
    return jsonify({'success': True, 'message': 'Disconnected from Roblox'}), 200


@app.route('/status', methods=['GET'])
def check_status():
    """Check authentication status"""
    if 'roblox_user' in session:
        return jsonify({
            'authenticated': True,
            'user': session['roblox_user'],
            'server_status': server_join_status
        }), 200
    else:
        return jsonify({
            'authenticated': False,
            'message': 'No active Roblox connection',
            'server_status': server_join_status
        }), 200


@app.route('/server-status', methods=['GET'])
def get_server_status():
    """Get detailed server join status"""
    return jsonify(server_join_status), 200


@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Internal server error'}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
