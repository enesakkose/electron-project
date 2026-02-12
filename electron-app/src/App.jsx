import { useState, useRef, useEffect, useCallback } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './App.css'

function App() {
  const [input, setInput] = useState('')
  const [messages, setMessages] = useState([
    { role: 'ai', text: 'Sisteme hoş geldiniz. Ben Claude. Bugün emrinizdeyim.' },
  ])
  const [isLoading, setIsLoading] = useState(false)
  const [logs, setLogs] = useState([])
  const [previewStatus, setPreviewStatus] = useState('idle') // 'idle', 'starting', 'running', 'error'
  const [iframeSrc, setIframeSrc] = useState('about:blank')
  const [screenshot, setScreenshot] = useState(null) // { base64, preview }
  const [componentNames, setComponentNames] = useState([])
  const [screenNames, setScreenNames] = useState([])
  const [selectedScreen, setSelectedScreen] = useState('')
  const [isDragging, setIsDragging] = useState(false)

  const messagesEndRef = useRef(null)
  const logEndRef = useRef(null)
  const pollingRef = useRef(null)
  const startTimeoutRef = useRef(null)
  const fileInputRef = useRef(null)
  const iframeRef = useRef(null)

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages])

  // Fetch system info and components on mount
  useEffect(() => {
    fetch('http://localhost:8000/system-info').catch(() =>
      console.error('Sistem bilgisi alınamadı'),
    )

    // Fetch component & screen names
    fetch('http://localhost:8000/components')
      .then((res) => res.json())
      .then((data) => {
        setComponentNames(data.components || [])
        setScreenNames(data.screens || [])
        console.log('🧩 Components loaded:', data.components)
        console.log('📱 Screens loaded:', data.screens)
        console.log('🗺️ Route map:', data.route_map)
      })
      .catch(() => console.error('Component/Screen listesi alınamadı'))

    const eventSource = new EventSource('http://localhost:8000/logs')
    eventSource.onmessage = (event) => {
      const msg = event.data
      setLogs((prev) => [...prev.slice(-100), msg])
    }
    return () => eventSource.close()
  }, [])

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  // No longer auto-detecting iframe URL (cross-origin blocks it)
  // User selects the screen from a dropdown instead

  // Handle file to base64
  const fileToBase64 = (file) => {
    return new Promise((resolve) => {
      const reader = new FileReader()
      reader.onloadend = () => resolve(reader.result)
      reader.readAsDataURL(file)
    })
  }

  // Handle screenshot file selection
  const handleScreenshotSelect = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    const base64 = await fileToBase64(file)
    setScreenshot({ base64, preview: base64 })
    // Reset file input
    if (fileInputRef.current) fileInputRef.current.value = ''
  }

  // Handle paste from clipboard
  const handlePaste = useCallback(async (e) => {
    const items = e.clipboardData?.items
    if (!items) return

    for (const item of items) {
      if (item.type.startsWith('image/')) {
        e.preventDefault()
        const file = item.getAsFile()
        const base64 = await fileToBase64(file)
        setScreenshot({ base64, preview: base64 })
        break
      }
    }
  }, [])

  const handleDragOver = (e) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    if (file && file.type.startsWith('image/')) {
      handleScreenshotSelect({ target: { files: [file] } })
    }
  }

  // Remove screenshot
  const removeScreenshot = () => {
    setScreenshot(null)
  }

  const runExpoCommand = async (command) => {
    try {
      setPreviewStatus('starting')
      setIframeSrc('about:blank') // Reset iframe when starting
      await fetch('http://localhost:8000/expo-command', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command }),
      })

      if (command === 'web') {
        // Mevcut polling ve timeout'ları temizle
        if (pollingRef.current) clearInterval(pollingRef.current)
        if (startTimeoutRef.current) clearTimeout(startTimeoutRef.current)

        // Sunucunun ayağa kalkması ve portun tamamen boşalması için kısa bir ara verip polling'e başla
        startTimeoutRef.current = setTimeout(() => {
          checkServerReady()
        }, 2000)
      }
    } catch (e) {
      console.error('Komut çalıştırılamadı', e)
      setPreviewStatus('error')
      setMessages((prev) => [
        ...prev,
        { role: 'ai', text: '❌ Önizleme başlatılamadı. Lütfen tekrar deneyin.' },
      ])
    }
  }

  const checkServerReady = async () => {
    let attempts = 0
    const maxAttempts = 60 // 60 saniye boyunca deniyoruz

    if (pollingRef.current) clearInterval(pollingRef.current)

    pollingRef.current = setInterval(async () => {
      try {
        await fetch('http://localhost:8081', {
          mode: 'no-cors',
          cache: 'no-store',
        })
        clearInterval(pollingRef.current)
        pollingRef.current = null
        console.log('Sunucu hazır!')
        setPreviewStatus('running')
        setIframeSrc('http://localhost:8081?' + Date.now())
      } catch {
        attempts++
        if (attempts >= maxAttempts) {
          clearInterval(pollingRef.current)
          pollingRef.current = null
          setPreviewStatus('error')
          console.error('Sunucu zaman aşımına uğradı')
        }
      }
    }, 1000)
  }
  const handleStopPreview = async () => {
    try {
      // Mevcut polling ve timeout'ları temizle
      if (pollingRef.current) clearInterval(pollingRef.current)
      if (startTimeoutRef.current) clearTimeout(startTimeoutRef.current)
      pollingRef.current = null
      startTimeoutRef.current = null

      await fetch('http://localhost:8000/stop-preview', { method: 'POST' })
      setPreviewStatus('idle')
      setIframeSrc('about:blank')
    } catch (e) {
      console.error('Durdurma hatası:', e)
    }
  }

  const sendMessage = async (overrideText = '', silent = false, isConfirmed = false) => {
    const textToSend = overrideText || input
    if (!textToSend.trim() || isLoading) return

    // Use selected screen as current page context
    const page = selectedScreen || null

    // Capture screenshot info for message display
    const msgScreenshot = screenshot?.preview || null

    if (!silent) {
      const userMsg = { role: 'user', text: textToSend, screenshot: msgScreenshot }
      setMessages((prev) => [...prev, userMsg])
    }

    if (!overrideText) setInput('')
    setScreenshot(null)
    setIsLoading(true)

    // Capture live DOM text from iframe for context
    let domText = ''
    try {
      if (iframeRef.current?.contentWindow?.document?.body) {
        domText = iframeRef.current.contentWindow.document.body.innerText
      }
    } catch (e) {
      console.warn('Live DOM capture failed:', e)
    }

    // Geçmişi hazırla (sadece metinleri al)
    const history = messages.map((m) => ({
      role: m.role,
      content: m.text,
    }))

    try {
      // Build request body
      const body = {
        prompt: textToSend,
        history: history,
        component_names: componentNames,
        current_page: page ? `screen:${page}` : null,
        dom_text: domText, // Add live content
        is_confirmed: isConfirmed,
      }

      // Add screenshot base64 if available
      if (screenshot?.base64) {
        body.screenshot = screenshot.base64
      }

      const response = await fetch('http://localhost:8000/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })

      if (!response.ok) throw new Error('Sunucu hatası')

      const data = await response.json()
      const aiText = data.responses[0].content[0].text
      const confirmationCommand = data.confirmation

      if (data.reloadRequired) {
        console.log('Dosya güncellendi, Hot Reload bekleniyor...')
      }

      if (confirmationCommand) {
        setMessages((prev) => [
          ...prev,
          {
            role: 'ai',
            text: aiText || `⚠️ Claude şu komutu çalıştırmak istiyor: \`${confirmationCommand}\``,
            isConfirmation: true,
            command: confirmationCommand,
          },
        ])
      } else {
        setMessages((prev) => [...prev, { role: 'ai', text: aiText || 'Yanıt alınamadı.' }])
      }
    } catch {
      setMessages((prev) => [...prev, { role: 'ai', text: 'Bağlantı hatası.' }])
    } finally {
      setIsLoading(false)
      setScreenshot(null) // Clear screenshot after sending
    }
  }

  const handleApproval = async (index, command, approved) => {
    // Önce butonları hemen gizle
    setMessages((prev) =>
      prev.map((msg, i) => (i === index ? { ...msg, isConfirmation: false } : msg)),
    )

    if (approved) {
      // Backend'e onay ver
      await fetch('http://localhost:8000/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ command }),
      })
      // Sessizce devam et, onaylı olduğunu belirt
      sendMessage(`Onaylıyorum, şu komutu çalıştır: ${command}`, true, true)
    } else {
      setMessages((prev) => [...prev, { role: 'ai', text: 'İptal edildi.' }])
    }
  }

  const [currentTime, setCurrentTime] = useState(new Date())

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentTime(new Date())
    }, 60000)
    return () => clearInterval(timer)
  }, [])

  return (
    <div className='snack-studio'>
      <header className='studio-header'>
        <div className='logo'>📱 EXPO STUDIO</div>
        <div className='badge'>EMBEDDED PREVIEW</div>
      </header>

      <main className='studio-body'>
        {/* LEFT: Controls + Chat */}
        <section className='left-panel'>
          <div className='project-info'>
            <div className='info-title'>LingoLearn</div>
            <div className='info-path'>~/rast/lingolearn</div>
            <div className='info-status'>
              <span className='dot online'></span>
              <span>Ready</span>
            </div>
            {(componentNames.length > 0 || screenNames.length > 0) && (
              <div className='component-count'>
                🧩 {componentNames.length} component · 📱 {screenNames.length} screen
              </div>
            )}
          </div>

          {previewStatus === 'running' ? (
            <button className='stop-btn' onClick={handleStopPreview}>
              ⏹ STOP PREVIEW
            </button>
          ) : (
            <button
              className={`build-btn ${previewStatus === 'starting' ? 'loading' : ''}`}
              onClick={() => runExpoCommand('web')}
              disabled={previewStatus === 'starting'}
            >
              {previewStatus === 'starting' ? 'STARTING EXPO...' : '▶ START PREVIEW'}
            </button>
          )}

          <div
            className={`chat-container ${isDragging ? 'dragging' : ''}`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <div className='chat-messages'>
              {messages.map((msg, i) => (
                <div key={i} className={`chat-msg ${msg.role}`}>
                  {msg.screenshot && (
                    <div className='chat-screenshot'>
                      <img src={msg.screenshot} alt='Screenshot' />
                    </div>
                  )}
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.text}</ReactMarkdown>
                  {msg.isConfirmation && (
                    <div className='confirm-btns'>
                      <button className='yes' onClick={() => handleApproval(i, msg.command, true)}>
                        EVET
                      </button>
                      <button className='no' onClick={() => handleApproval(i, msg.command, false)}>
                        HAYIR
                      </button>
                    </div>
                  )}
                </div>
              ))}
              {isLoading && (
                <div className='chat-msg ai'>
                  <div className='spinner'></div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Screenshot Preview */}
            {screenshot && (
              <div className='screenshot-preview'>
                <img src={screenshot.preview} alt='Screenshot preview' />
                <button className='screenshot-remove' onClick={removeScreenshot}>
                  ✕
                </button>
              </div>
            )}

            <div className='chat-input' onPaste={handlePaste}>
              <button
                className='attach-btn'
                onClick={() => fileInputRef.current?.click()}
                title='Screenshot ekle'
              >
                📎
              </button>
              <input
                ref={fileInputRef}
                type='file'
                accept='image/*'
                style={{ display: 'none' }}
                onChange={handleScreenshotSelect}
              />
              <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && sendMessage()}
                placeholder='Bir şey yazın... (Ctrl+V ile SS yapıştırın)'
                disabled={isLoading}
              />
              <button
                onClick={() => sendMessage()}
                disabled={isLoading || (!input.trim() && !screenshot)}
              >
                →
              </button>
            </div>
          </div>
        </section>

        {/* RIGHT: iPhone Preview + Terminal */}
        <section className='right-panel'>
          <div className='iphone-wrapper'>
            <div className='simulator-chrome'>
              {/* Simulator Toolbar */}
              <div className='sim-toolbar'>
                <div className='sim-toolbar-left'>
                  <span className='sim-device-name'>iPhone 17 Pro Max - iOS 26.1</span>
                </div>
                <div className='sim-toolbar-right'>
                  <select
                    className='screen-selector'
                    value={selectedScreen}
                    onChange={(e) => setSelectedScreen(e.target.value)}
                    title='Aktif ekranı seç'
                  >
                    <option value=''>📍 Ekran seç...</option>
                    {screenNames.map((name) => (
                      <option key={name} value={name}>
                        📱 {name}
                      </option>
                    ))}
                  </select>
                  <button
                    className='sim-tool-btn reload-btn'
                    title='Reload'
                    onClick={() => {
                      setIframeSrc('http://localhost:8081?' + Date.now())
                    }}
                  >
                    ↻
                  </button>
                </div>
              </div>

              {/* Device Frame */}
              <div className='device-outer'>
                {/* Device Body */}
                <div className='device-body'>
                  {/* Status Bar */}
                  <div className='sim-status-bar'>
                    <div className='status-time'>
                      {currentTime.toLocaleTimeString([], {
                        hour: '2-digit',
                        minute: '2-digit',
                        hour12: false,
                      })}
                    </div>
                    <div className='status-icons'>
                      <span className='status-icon'>📶</span>
                      <span className='status-icon'>📡</span>
                      <span className='status-icon'>🔋</span>
                    </div>
                  </div>

                  {/* Dynamic Island */}
                  <div className='dynamic-island'>
                    <div className='island-camera'></div>
                  </div>

                  {/* Screen */}
                  {previewStatus === 'starting' && (
                    <div className='simulator-loading-overlay'>
                      <div className='spinner'></div>
                      <div className='loading-text'>Starting Expo Server...</div>
                      <div className='loading-subtext'>This may take a few seconds</div>
                    </div>
                  )}

                  <iframe
                    ref={iframeRef}
                    src={iframeSrc}
                    className='preview-iframe'
                    title='iOS Simulator'
                    scrolling='yes'
                  />

                  {/* Home Indicator */}
                  <div className='home-indicator'></div>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>
    </div>
  )
}

export default App
