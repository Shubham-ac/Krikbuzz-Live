# Krikbuzz Live – Architecture

## 1. Project Overview

Krikbuzz Live is a real-time cricket match centre built using React.js, Flask, MySQL, WebSockets, and Groq AI.

The application provides live match updates, AI-generated commentary, predictions, fan interaction, and match-related question answering.

## 2. System Architecture

```mermaid
flowchart TD
    A[User / Browser] --> B[React Frontend]
    B --> C[Flask REST API]
    B <-->|WebSocket| D[WebSocket Service]
    C --> E[MySQL Database]
    D --> E
    C --> F[AI Services]
    F --> G[Groq API]
    H[Ball Simulator] --> E
    H --> D
    H --> F
```

## 3. Main Components

### Frontend – React.js
- Displays live cricket score and ball-by-ball updates.
- Provides login and signup.
- Handles predictions, leaderboard, and fan chat.
- Receives real-time updates through WebSockets.
- Supports voice interaction and offline scorecard.

### Backend – Python Flask
- Provides REST APIs for authentication and match operations.
- Handles predictions, leaderboard, and chat.
- Manages WebSocket communication.
- Integrates AI services.

### Database – MySQL
Stores application data such as:
- Users
- Match balls
- Predictions
- Chat messages

### AI Integration – Groq
Used for:
- Ball-by-ball AI commentary.
- Ask the Match question answering.
- Fan chat moderation.

### Ball Simulator
Generates demo match ball events and broadcasts updates for the live match experience.

## 4. Real-Time Data Flow

1. The ball simulator generates a ball event.
2. The event is stored in MySQL.
3. The WebSocket service broadcasts the update.
4. Connected React clients receive the event.
5. The frontend updates the live scoreboard.

## 5. Data Model Overview

The application uses MySQL to manage the following main data entities:

- Users – account and authentication information.
- Balls – match ball events and scores.
- Predictions – user predictions and points.
- Chat Messages – fan messages and moderation results.

## 6. Technology Trade-offs

| Technology | Reason for Selection |
|---|---|
| React.js | Component-based frontend development |
| Flask | Lightweight Python backend |
| MySQL | Relational data storage |
| WebSockets | Real-time communication |
| Groq | AI-powered features |

## 7. Security

- JWT-based authentication.
- Password handling through backend authentication logic.
- AI-based fan chat moderation.
- Environment variables for secret configuration.
- Backend API access control.

## 8. Offline Support

The frontend includes Progressive Web