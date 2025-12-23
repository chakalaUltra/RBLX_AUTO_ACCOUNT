# Roblox Account Connector

A Flask-based API that allows you to connect your Roblox account via your `.ROBLOSECURITY` cookie.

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
    "cookie_hash": 1234567890
  }
}
```

### 2. **GET /user** - Get Your Authenticated User Info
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

### 3. **GET /status** - Check Authentication Status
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

### 4. **POST /disconnect** - Disconnect Your Account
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

## Features

✅ Secure session management  
✅ Validates cookies with official Roblox API  
✅ Fetches user information  
✅ Session-based authentication  
✅ Error handling  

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
