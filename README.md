# Krikbuzz Live 🏏

**An AI-Powered Real-Time Cricket Match Centre**

Krikbuzz Live is a real-time cricket match platform that combines live match updates, AI-powered insights, fan interaction, and match predictions in one place.

## 🚀 Technologies Used

- **Frontend:** React.js, Vite
- **Backend:** Python, Flask
- **Database:** MySQL
- **AI:** Groq API
- **Real-Time Communication:** WebSocket
- **Authentication:** JWT

## ✨ Features

- Live cricket scoreboard with ball-by-ball updates.
- Real-time match updates using WebSockets.
- AI-generated ball commentary.
- Ask the Match AI assistant.
- Predict next-over runs.
- Leaderboard for fan predictions.
- Fan chat with AI moderation.
- Wicket push notifications.
- Voice-based Ask the Match with spoken answers.
- PWA support with offline scorecard.

## 📁 Project Structure

```text
Krikbuzz_Live/
├── backend/
│   ├── database/
│   ├── routes/
│   ├── services/
│   ├── utils/
│   ├── app.py
│   ├── config.py
│   ├── extensions.py
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── .gitignore
│
└── README.md
```

## ⚙️ Setup Instructions

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd Krikbuzz-Live
```

### 2. Backend Setup

```bash
cd backend
py -m venv venv
```

Activate virtual environment:

**Windows PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create `.env` using `.env.example` as a reference and configure your own credentials.

Start backend:

```bash
py app.py
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the Vite URL displayed in the terminal.

## 🔐 Environment Variables

Configure these variables in `backend/.env`:

- FLASK_SECRET_KEY
- JWT_SECRET_KEY
- DB_HOST
- DB_USER
- DB_PASSWORD
- DB_NAME
- DB_PORT
- GROQ_API_KEY
- GROQ_MODEL

**Never commit your actual `.env` file or API keys.**

## 🗄️ Database

Krikbuzz Live uses MySQL to store application data such as users, match balls, predictions, and chat messages.

Create and configure the database before running the backend.

## 🤖 AI Integration

Groq API is used for AI-powered match commentary, match-related questions, and chat moderation.

## 📱 Progressive Web App

The frontend includes PWA functionality and an offline scorecard experience.

## 🧪 Project Status

Core features and bonus features have been implemented and tested locally. Deployment and production verification are separate steps.

## 👨‍💻 Development

This project was developed as a real-time cricket application using React, Flask, MySQL, WebSockets, and Groq AI.
