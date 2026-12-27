
import { useState, useEffect, useRef } from 'react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000/api'

function App() {
  // States
  const [isLogin, setIsLogin] = useState(true)
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [token, setToken] = useState(
    () => localStorage.getItem('krikbuzz_token') || ''
  )
  const [user, setUser] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('krikbuzz_user')) || null
    } catch {
      return null
    }
  })
  const [matches, setMatches] = useState([])

  const [score, setScore] = useState(() => {
    try {
      const savedScore = localStorage.getItem('krikbuzz_last_score')
      return savedScore ? JSON.parse(savedScore) : null
    } catch {
      return null
    }
  })

  const [isOnline, setIsOnline] = useState(navigator.onLine)
  const [lastSeq, setLastSeq] = useState(0)
  const [scoreLoaded, setScoreLoaded] = useState(false)
  const lastSeqRef = useRef(0)

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const [predictionBucket, setPredictionBucket] = useState('')
  const [predictionMessage, setPredictionMessage] = useState('')
  const [predictionLoading, setPredictionLoading] = useState(false)

  const [leaderboard, setLeaderboard] = useState([])

  const [chatText, setChatText] = useState('')
  const [chatMessages, setChatMessages] = useState([])
  const [chatMessage, setChatMessage] = useState('')
  const [chatLoading, setChatLoading] = useState(false)

  const [question, setQuestion] = useState('')
  const [isListening, setIsListening] = useState(false)
  const [answer, setAnswer] = useState('')
  const [askLoading, setAskLoading] = useState(false)

  // Save last score
  useEffect(() => {
    if (score) {
      localStorage.setItem('krikbuzz_last_score', JSON.stringify(score))
    }
  }, [score])

  // Online / Offline Detection
  useEffect(() => {
    const handleOnline = () => setIsOnline(true)
    const handleOffline = () => setIsOnline(false)

    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)

    return () => {
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('offline', handleOffline)
    }
  }, [])

  // Keep latest sequence number
  useEffect(() => {
    lastSeqRef.current = lastSeq
  }, [lastSeq])

  // Restore token after page refresh
  useEffect(() => {
    if (token) {
      window.krikbuzzToken = token
    }
  }, [token])

  // Load initial data after page refresh
  useEffect(() => {
    if (!token || !user) return

    let cancelled = false

    async function loadInitialData() {
      try {
        const [matchResponse, scoreResponse] = await Promise.all([
          fetch(`${API_URL}/matches`),
          fetch(`${API_URL}/matches/demo/score`)
        ])

        const matchData = await matchResponse.json()
        const scoreData = await scoreResponse.json()

        if (cancelled) return

        if (matchResponse.ok) {
          setMatches(matchData.matches || [])
        }

        if (scoreResponse.ok && scoreData.scores?.length > 0) {
          setScore(scoreData.scores[0])
          lastSeqRef.current = scoreData.last_seq
          setLastSeq(scoreData.last_seq)
        }

        await fetchLeaderboard()
      } catch (err) {
        console.error('Initial Data Error:', err)
      } finally {
        if (!cancelled) {
          setScoreLoaded(true)
        }
      }
    }

    loadInitialData()

    return () => {
      cancelled = true
    }
  }, [])


  // Authentication
  async function handleAuth(e) {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const endpoint = isLogin ? 'login' : 'signup'
      const body = isLogin
        ? { email, password }
        : { name, email, password }

      const response = await fetch(`${API_URL}/auth/${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(data.error || 'Authentication failed')
      }

      // Wait for initial score before connecting WebSocket
      setScoreLoaded(false)
      setLastSeq(0)
      lastSeqRef.current = 0

      setToken(data.token)
      window.krikbuzzToken = data.token
      setUser(data.user)
      localStorage.setItem('krikbuzz_token', data.token)
      localStorage.setItem('krikbuzz_user', JSON.stringify(data.user))

      const matchResponse = await fetch(`${API_URL}/matches`)
      const matchData = await matchResponse.json()

      if (matchResponse.ok) {
        setMatches(matchData.matches || [])
      }

      const scoreResponse = await fetch(`${API_URL}/matches/demo/score`)
      const scoreData = await scoreResponse.json()

      if (scoreResponse.ok && scoreData.scores.length > 0) {
        setScore(scoreData.scores[0])

        lastSeqRef.current = scoreData.last_seq
        setLastSeq(scoreData.last_seq)
      }

      // Initial score loading completed
      setScoreLoaded(true)

      await fetchLeaderboard()
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  // Wicket Notifications
  async function enableWicketNotifications() {
    if (!('Notification' in window)) {
      alert('This browser does not support notifications.')
      return
    }

    const permission = await Notification.requestPermission()

    if (permission === 'granted') {
      new Notification('Krikbuzz Live', {
        body: 'Wicket notifications enabled!'
      })
    }
  }

  // Logout
  function handleLogout() {
    setToken('')
    window.krikbuzzToken = null
    setUser(null)
    localStorage.removeItem('krikbuzz_token')
    localStorage.removeItem('krikbuzz_user')
    setMatches([])
    setEmail('')
    setPassword('')
    setName('')

    setScoreLoaded(false)
    setLastSeq(0)
    lastSeqRef.current = 0
  }

  // Predictions
  async function handlePrediction(e) {
    e.preventDefault()
    setPredictionMessage('')
    setPredictionLoading(true)

    try {
      const response = await fetch(`${API_URL}/matches/demo/predictions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          innings: score.innings,
          over: Math.floor(score.legal_balls / 6) + 2,
          bucket: predictionBucket
        })
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Prediction failed')

      setPredictionMessage('Prediction submitted successfully!')
      await fetchLeaderboard()
      setPredictionBucket('')
    } catch (err) {
      setPredictionMessage(err.message)
    } finally {
      setPredictionLoading(false)
    }
  }

  // Leaderboard
  async function fetchLeaderboard() {
    try {
      const response = await fetch(`${API_URL}/matches/demo/leaderboard`)
      const data = await response.json()

      if (response.ok) {
        setLeaderboard(data.leaderboard || [])
      }
    } catch (err) {
      console.error('Leaderboard Error:', err)
    }
  }

  // Fan Chat
  async function handleChat(e) {
    e.preventDefault()
    setChatMessage('')
    setChatLoading(true)

    try {
      const response = await fetch(`${API_URL}/matches/demo/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ text: chatText })
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Message could not be sent')

      setChatText('')
    } catch (err) {
      setChatMessage(err.message)
    } finally {
      setChatLoading(false)
    }
  }

  // Voice Input
  function startVoiceInput() {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition

    if (!SpeechRecognition) {
      alert('Voice recognition is not supported in this browser.')
      return
    }

    const recognition = new SpeechRecognition()
    recognition.lang = 'en-IN'
    recognition.interimResults = false

    recognition.onstart = () => setIsListening(true)
    recognition.onend = () => setIsListening(false)

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript
      setQuestion(transcript)
    }

    recognition.onerror = () => {
      setIsListening(false)
      alert('Voice recognition failed. Please try again.')
    }

    recognition.start()
  }

  // Ask the Match
  async function handleAsk(e) {
    e.preventDefault()
    setAnswer('')
    setAskLoading(true)

    try {
      const response = await fetch(`${API_URL}/matches/demo/ask`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({ question })
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Question failed')

      setAnswer(data.answer)

      const speech = new SpeechSynthesisUtterance(data.answer)
      speech.lang = 'en-IN'
      window.speechSynthesis.cancel()
      window.speechSynthesis.speak(speech)

      setQuestion('')
    } catch (err) {
      setAnswer(err.message)
    } finally {
      setAskLoading(false)
    }
  }

  // WebSocket Connection
  useEffect(() => {
    if (!user || !scoreLoaded || lastSeqRef.current === 0) return

    let ws = null
    let reconnectTimer = null
    let cancelled = false
    let heartbeatTimer = null

    const connect = () => {
      if (cancelled) return

      ws = new WebSocket(
        `${import.meta.env.VITE_WS_URL || 'ws://127.0.0.1:5000/ws'}?matchId=demo&since=${lastSeqRef.current}`
      )

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)

        if (data.type === 'ping') {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'pong' }))
          }
          return
        }

        if (data.type === 'ball') {
          const seq = Number(data.seq)

          if (seq <= lastSeqRef.current) return

          if (
            data.wickets > 0 &&
            'Notification' in window &&
            Notification.permission === 'granted'
          ) {
            new Notification('WICKET! - Krikbuzz Live', {
              body: 'A wicket has fallen in the live match!'
            })
          }

          setScore((prev) => {
            if (!prev || data.innings !== prev.innings) return prev

            const legalBalls = prev.legal_balls + (data.is_legal ? 1 : 0)
            const runs = prev.runs + data.runs
            const wickets = prev.wickets + data.wickets

            return {
              ...prev,
              runs,
              wickets,
              legal_balls: legalBalls,
              overs: `${Math.floor(legalBalls / 6)}.${legalBalls % 6}`,
              run_rate: legalBalls > 0
                ? Number((runs * 6 / legalBalls).toFixed(2))
                : 0
            }
          })

          lastSeqRef.current = seq
          setLastSeq(seq)
        }

        if (data.type === 'chat') {
          setChatMessages(prev => {
            const newMessage = data.data

            if (
              prev.some(
                message => String(message.id) === String(newMessage.id)
              )
            ) {
              return prev
            }

            return [...prev, newMessage]
          })
        }
      }

      ws.onopen = () => {
        console.log('WebSocket connected')

        heartbeatTimer = setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'ping' }))
          }
        }, 15000)
      }

      ws.onerror = (event) => {
        console.error('WebSocket Error:', event)
      }

      ws.onclose = () => {
        clearInterval(heartbeatTimer)


        if (!cancelled) {
          console.log('WebSocket closed. Reconnecting in 3 seconds...')
          reconnectTimer = setTimeout(connect, 3000)
        }
      }
    }

    connect()

    return () => {
      cancelled = true
      clearTimeout(reconnectTimer)
      clearInterval(heartbeatTimer)
      if (ws) ws.close()
    }
  }, [user, scoreLoaded])

  // Offline Scorecard
  if (!isOnline && score && !user) {
    return (
      <div className="app-shell">
        <header className="topbar">
          <a className="brand" href="#">
            <span className="brand-icon">K</span>
            <span>Krikbuzz <strong>Live</strong></span>
          </a>

          <div className="topbar-right">
            <span className="user-label">OFFLINE MODE</span>
          </div>
        </header>

        <main className="dashboard">
          <div className="error-message" role="status">
            You are offline. Showing the last saved score.
          </div>

          <section className="score-card">
            <div className="score-card-top">
              <span className="score-label">KRIKBUZZ LIVE · DEMO MATCH</span>
              <span className="innings-label">INNINGS {score.innings}</span>
            </div>

            <p className="team-label">TEAM SCORE</p>

            <div className="main-score">
              {score.runs}<span>/{score.wickets}</span>
            </div>

            <div className="score-stats">
              <div>
                <span>Overs</span>
                <strong>{score.overs}</strong>
              </div>

              <div>
                <span>Run Rate</span>
                <strong>{score.run_rate}</strong>
              </div>

              <div>
                <span>Match Status</span>
                <strong className="status-live">Last Saved</strong>
              </div>
            </div>
          </section>
        </main>
      </div>
    )
  }

  // Main Dashboard
  if (user) {
    return (
      <div className="app-shell">
        <header className="topbar">
          <a className="brand" href="#">
            <span className="brand-icon">K</span>
            <span>Krikbuzz <strong>Live</strong></span>
          </a>

          <div className="topbar-right">
            <span className="user-label">Welcome, {user.name}</span>
            <button className="logout-btn" onClick={handleLogout}>
              Logout
            </button>
          </div>
        </header>

        <main className="dashboard">
          {!isOnline && (
            <div className="error-message" role="status">
              You are offline. Showing the last saved score.
            </div>
          )}

          <div className="page-heading">
            <div>
              <p className="eyebrow">LIVE CRICKET CENTRE</p>
              <h1>Match Dashboard</h1>
              <p className="subheading">Follow the match and join the action.</p>
            </div>

            <span className="live-pill"><span /> LIVE</span>

            <button
              className="primary-btn"
              type="button"
              onClick={enableWicketNotifications}
            >
              Enable Wicket Notifications
            </button>
          </div>

          {score && (
            <section className="score-card">
              <div className="score-card-top">
                <span className="score-label">KRIkBUZZ LIVE · DEMO MATCH</span>
                <span className="innings-label">INNINGS {score.innings}</span>
              </div>

              <p className="team-label">TEAM SCORE</p>

              <div className="main-score">
                {score.runs}<span>/{score.wickets}</span>
              </div>

              <div className="score-stats">
                <div>
                  <span>Overs</span>
                  <strong>{score.overs}</strong>
                </div>

                <div>
                  <span>Run Rate</span>
                  <strong>{score.run_rate}</strong>
                </div>

                <div>
                  <span>Match Status</span>
                  <strong className="status-live">Live</strong>
                </div>
              </div>
            </section>
          )}

          <div className="content-grid">

            {/* Prediction Panel */}
            <section className="panel prediction-panel">
              <div className="panel-heading">
                <div className="panel-icon">🏏</div>
                <div>
                  <h2>Predict Next Over</h2>
                  <p>Choose the expected runs</p>
                </div>
              </div>

              {score && (
                <form onSubmit={handlePrediction}>
                  <div className="prediction-options">
                    {['0-5', '6-10', '11+'].map(bucket => (
                      <button
                        type="button"
                        key={bucket}
                        className={`prediction-option ${predictionBucket === bucket ? 'selected' : ''}`}
                        onClick={() => setPredictionBucket(bucket)}
                      >
                        <strong>{bucket}</strong>
                        <span>Runs</span>
                      </button>
                    ))}
                  </div>

                  <button
                    className="primary-btn full-btn"
                    type="submit"
                    disabled={predictionLoading || !predictionBucket}
                  >
                    {predictionLoading ? 'Submitting...' : 'Submit Prediction'}
                  </button>
                </form>
              )}

              {predictionMessage && (
                <p className="feedback-message" role="status">
                  {predictionMessage}
                </p>
              )}
            </section>

            {/* Leaderboard Panel */}
            <section className="panel leaderboard-panel">
              <div className="panel-heading">
                <div className="panel-icon">🏆</div>
                <div>
                  <h2>Leaderboard</h2>
                  <p>Top match predictors</p>
                </div>
              </div>

              {leaderboard.length === 0 ? (
                <p className="empty-state">No leaderboard data available.</p>
              ) : (
                <div className="leaderboard-list">
                  {leaderboard.map(player => (
                    <div className="player-row" key={player.user_id}>
                      <span className="rank-number">{player.rank}</span>

                      <div className="player-info">
                        <strong>{player.name}</strong>
                        <span>{player.predictions_count} predictions</span>
                      </div>

                      <strong className="player-points">
                        {player.total_points} pts
                      </strong>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Ask the Match Panel */}
            <section className="panel ask-panel">
              <div className="panel-heading">
                <div className="panel-icon">✨</div>
                <div>
                  <h2>Ask the Match</h2>
                  <p>Get answers using match data</p>
                </div>
              </div>

              <form onSubmit={handleAsk} className="inline-form">
                <input
                  type="text"
                  placeholder="Ask a question about the match..."
                  value={question}
                  onChange={e => setQuestion(e.target.value)}
                  required
                />

                <button
                  className="primary-btn"
                  type="button"
                  onClick={startVoiceInput}
                >
                  {isListening ? 'Listening...' : '🎤 Speak'}
                </button>

                <button
                  className="primary-btn"
                  type="submit"
                  disabled={askLoading || !question.trim()}
                >
                  {askLoading ? 'Thinking...' : 'Ask'}
                </button>
              </form>

              {answer && (
                <div className="answer-box" role="status">
                  {answer}
                </div>
              )}
            </section>

            {/* Fan Chat Panel */}
            <section className="panel chat-panel">
              <div className="panel-heading">
                <div className="panel-icon">💬</div>
                <div>
                  <h2>Fan Chat</h2>
                  <p>Talk with other fans</p>
                </div>
              </div>

              <div className="chat-messages">
                {chatMessages.length === 0 ? (
                  <p className="empty-state">
                    No messages yet. Start the conversation!
                  </p>
                ) : (
                  chatMessages.map((message, index) => (
                    <div className="chat-message" key={message.id || index}>
                      <strong>{message.name || user.name}</strong>
                      <p>{message.text}</p>
                    </div>
                  ))
                )}
              </div>

              <form onSubmit={handleChat} className="inline-form">
                <input
                  type="text"
                  placeholder="Type your message..."
                  value={chatText}
                  onChange={e => setChatText(e.target.value)}
                  maxLength={1000}
                  required
                />

                <button
                  className="primary-btn"
                  type="submit"
                  disabled={chatLoading || !chatText.trim()}
                >
                  {chatLoading ? 'Sending...' : 'Send'}
                </button>
              </form>

              {chatMessage && (
                <p className="error-message" role="alert">
                  {chatMessage}
                </p>
              )}
            </section>

            {/* Live Matches Panel */}
            <section className="panel matches-panel">
              <div className="panel-heading">
                <div className="panel-icon">🏟️</div>
                <div>
                  <h2>Live Matches</h2>
                  <p>Available matches</p>
                </div>
              </div>

              {matches.length === 0 ? (
                <p className="empty-state">No matches available.</p>
              ) : (
                matches.map(match => (
                  <div className="match-row" key={match.id}>
                    <div>
                      <strong>{match.title}</strong>
                      <span>Innings {match.innings}</span>
                    </div>

                    <span className="match-status">{match.status}</span>
                  </div>
                ))
              )}
            </section>
          </div>

          <footer className="footer">
            Krikbuzz Live · Live Cricket Match Centre with AI
          </footer>
        </main>
      </div>
    )
  }

  // Login / Signup Page
  return (
    <div className="auth-page">
      <div className="auth-brand">
        <span className="brand-icon">K</span>
        <span>Krikbuzz <strong>Live</strong></span>
      </div>

      <div className="auth-layout">
        <div className="auth-intro">
          <p className="eyebrow">YOUR MATCH. YOUR MOMENT.</p>
          <h1>Cricket is better when you're part of it.</h1>
          <p>
            Follow live scores, predict the next over and connect with cricket fans.
          </p>

          <div className="auth-feature">
            <span>🏏</span> Live scores and match updates
          </div>

          <div className="auth-feature">
            <span>🏆</span> Predictions and leaderboard
          </div>

          <div className="auth-feature">
            <span>✨</span> AI-powered match assistant
          </div>
        </div>

        <section className="auth-card">
          <p className="eyebrow">WELCOME TO KRIKBUZZ</p>
          <h2>{isLogin ? 'Fan Login' : 'Create Account'}</h2>

          <p className="auth-description">
            {isLogin
              ? 'Sign in to join the live match.'
              : 'Create your fan account to get started.'}
          </p>

          <form onSubmit={handleAuth} className="auth-form">
            {!isLogin && (
              <label>
                Full Name
                <input
                  type="text"
                  placeholder="Enter your name"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  required
                />
              </label>
            )}

            <label>
              Email Address
              <input
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={e => setEmail(e.target.value)}
                required
              />
            </label>

            <label>
              Password
              <input
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
                minLength={10}
              />
            </label>

            {error && (
              <p className="error-message" role="alert">{error}</p>
            )}

            <button
              className="primary-btn full-btn"
              type="submit"
              disabled={loading}
            >
              {loading
                ? 'Please wait...'
                : isLogin
                  ? 'Login to Krikbuzz'
                  : 'Create Account'}
            </button>
          </form>

          <div className="auth-switch">
            {isLogin
              ? "Don't have an account?"
              : 'Already have an account?'}

            <button onClick={() => {
              setIsLogin(!isLogin)
              setError('')
            }}>
              {isLogin ? 'Sign Up' : 'Login'}
            </button>
          </div>
        </section>
      </div>
    </div>
  )
}

export default App