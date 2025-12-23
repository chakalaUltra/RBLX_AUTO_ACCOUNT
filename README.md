# Roblox Account Connector

A Flask-based API that allows you to connect your Roblox account via your `.ROBLOSECURITY` cookie and automatically join game servers.

## Getting Started

Your server is running on `http://localhost:5000`

## API Endpoints

### 1. **POST /connect** - Connect Your Roblox Account
Connect your Roblox account using your `.ROBLOSECURITY` cookie.

**Request:**
```bash
curl -X POST http://localhost:5000/connect \
  -H "Content-Type: application/json" \
  -d '{"cookie": "YOUR_ROBLOSECURITY_COOKIE_HERE"}'
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Successfully connected to Roblox account",
  "user": {
    "id": 123456789,
    "username": "your_username",
    "display_name": "Your Display Name",
    "cookie": "stored_for_game_joining"
  }
}
```

### 2. **POST /join** - Automatically Join a Game
Automatically join a Roblox game server from a link. Requires authentication.

**Request:**
```bash
curl -X POST http://localhost:5000/join \
  -H "Content-Type: application/json" \
  -d '{"game_link": "https://www.roblox.com/games/123456789"}'
```

Or use just the game ID:
```bash
curl -X POST http://localhost:5000/join \
  -H "Content-Type: application/json" \
  -d '{"game_link": "123456789"}'
```

**Response (Success):**
```json
{
  "user_id": 123456789,
  "username": "your_username",
  "game_info": {
    "game_id": "123456789",
    "universe_id": 987654321,
    "game_name": "Game Name",
    "available_servers": 5,
    "message": "Game found. 5 servers available",
    "servers": [...]
  },
  "join_instructions": "Click the join_url to enter the game server"
}
```

### 3. **GET /user** - Get Your Authenticated User Info
Requires authentication (must have connected first).

**Request:**
```bash
curl http://localhost:5000/user
```

**Response:**
```json
{
  "session_user": { ... },
  "detailed_info": { ... }
}
```

### 4. **GET /status** - Check Authentication Status
Check if you're currently connected to a Roblox account.

**Request:**
```bash
curl http://localhost:5000/status
```

**Response (Connected):**
```json
{
  "authenticated": true,
  "user": { ... }
}
```

**Response (Not Connected):**
```json
{
  "authenticated": false,
  "message": "No active Roblox connection"
}
```

### 5. **POST /disconnect** - Disconnect Your Account
Requires authentication.

**Request:**
```bash
curl -X POST http://localhost:5000/disconnect
```

**Response:**
```json
{
  "success": true,
  "message": "Disconnected from Roblox"
}
```

## How to Get Your .ROBLOSECURITY Cookie

1. Open Roblox.com in your browser
2. Log in to your account
3. Open Developer Tools (F12)
4. Go to **Application** → **Cookies** → Select `roblox.com`
5. Find the cookie named `.ROBLOSECURITY`
6. Copy the entire cookie value
7. Use it in the `/connect` endpoint

⚠️ **Security Warning:** Never share your `.ROBLOSECURITY` cookie with anyone. It's equivalent to your password!

## Usage Example

**Step 1: Connect your account**
```bash
curl -X POST http://localhost:5000/connect \
  -H "Content-Type: application/json" \
  -d '{"cookie": "YOUR_COOKIE_HERE"}'
```

**Step 2: Join a game using a link**
```bash
curl -X POST http://localhost:5000/join \
  -H "Content-Type: application/json" \
  -d '{"game_link": "https://www.roblox.com/games/123456789"}'
```

**Step 3: Check your status**
```bash
curl http://localhost:5000/status
```

## Features

✅ Secure session management with encrypted cookies  
✅ Validates cookies with official Roblox API  
✅ Automatically join game servers from links  
✅ Fetches available servers and game info  
✅ Session-based authentication  
✅ Supports multiple link formats  
✅ Error handling and validation  

## Development

Install dependencies:
```bash
python -m pip install -r requirements.txt
```

Run the server:
```bash
python main.py
```

The server will be available at `http://0.0.0.0:5000`

## Supported Game Link Formats

The `/join` endpoint supports multiple game link formats:
- `https://www.roblox.com/games/123456789`
- `https://roblox.com/games/123456789/game-name`
- `123456789` (direct game ID)
