import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import './App.css';

function App() {
  const [theme, setTheme] = useState('');
  const [story, setStory] = useState('');
  const [displayedStory, setDisplayedStory] = useState('');
  const [imageUrl, setImageUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [error, setError] = useState('');

  const [audioUrl, setAudioUrl] = useState('');
  const [withAudio, setWithAudio] = useState(false);
  const [isPlaying, setIsPlaying] = useState(false);

  const storyRef = useRef(null);
  const typingTimeoutRef = useRef(null);
  const audioRef = useRef(null);

  // Эффект для плавного скролла при печати текста
  useEffect(() => {
    if (storyRef.current) {
      storyRef.current.scrollTop = storyRef.current.scrollHeight;
    }
  }, [displayedStory]);

  // Функция для эффекта печатающегося текста
  const typeText = (text, index = 0) => {
    if (index < text.length) {
      setDisplayedStory(text.substring(0, index + 1));
      typingTimeoutRef.current = setTimeout(() => typeText(text, index + 1), 30);
    } else {
      setIsTyping(false);
    }
  };

  // Очистка таймера при размонтировании
  useEffect(() => {
    return () => {
      if (typingTimeoutRef.current) {
        clearTimeout(typingTimeoutRef.current);
      }
    };
  }, []);

  const generateStory = async () => {
    if (!theme.trim()) {
      setError('Пожалуйста, введите тему сказки');
      return;
    }

    setLoading(true);
    setError('');
    setStory('');
    setDisplayedStory('');
    setImageUrl('');

    // Очищаем предыдущий таймер печати
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current);
    }

    try {
      const response = await axios.post('http://localhost:8000/generate', {
        theme: theme,
        with_audio: withAudio
      });

      if (response.data.success) {
        // Устанавливаем полный текст и запускаем печать
        setStory(response.data.story);
        setIsTyping(true);
        typeText(response.data.story);

        // Если есть изображение, загружаем его
        if (response.data.image) {
            // Используем URL, который пришел с бэкенда
            setImageUrl(`http://localhost:8000${response.data.image.url}`);
        }

        // Если есть аудио, загружаем его
        if (response.data.audio) {
        setAudioUrl(`http://localhost:8000${response.data.audio.url}`);
        }
      } else {
        setError('Не удалось сгенерировать сказку');
      }
    } catch (err) {
      console.error('Ошибка:', err);
      setError(err.response?.data?.detail || 'Ошибка при генерации сказки');
    } finally {
      setLoading(false);
    }
  };

  const playAudio = () => {
    if (audioRef.current) {
        audioRef.current.play();
        setIsPlaying(true);
        }
    };

  const stopAudio = () => {
    if (audioRef.current) {
        audioRef.current.pause();
        audioRef.current.currentTime = 0;
        setIsPlaying(false);
        }
    };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !loading) {
      generateStory();
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>✨ Волшебный генератор сказок ✨</h1>
        <p>Придумай свою уникальную сказку с помощью искусственного интеллекта</p>
      </header>

      <div className="main-content">
        {/* Левая колонка - изображение */}
        <div className="image-section">
          <div className="image-container">
            {loading && !imageUrl ? (
              <div className="image-loading">
                <div className="spinner"></div>
                <p>Генерируем иллюстрацию...</p>
              </div>
            ) : imageUrl ? (
              <img src={imageUrl} alt="Иллюстрация к сказке" />
            ) : (
              <div className="image-placeholder">
                <svg viewBox="0 0 24 24">
                  <path d="M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z"/>
                </svg>
                <p>Здесь появится иллюстрация к сказке</p>
              </div>
            )}
          </div>
        </div>

        {/* Правая колонка - текст и ввод */}
        <div className="text-section">
          <div className="input-group">
            <input
              type="text"
              value={theme}
              onChange={(e) => setTheme(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Например: Ёжик в волшебном лесу"
              disabled={loading}
            />
            <button
              onClick={generateStory}
              disabled={loading || !theme.trim()}
            >
              {loading ? 'Сочиняем...' : '✨ Сочинить сказку'}
            </button>
          </div>

          <div style={{ marginBottom: '15px', display: 'flex', alignItems: 'center', gap: '10px' }}>
  <label style={{ color: 'white', display: 'flex', alignItems: 'center', gap: '5px' }}>
    <input
      type="checkbox"
      checked={withAudio}
      onChange={(e) => setWithAudio(e.target.checked)}
      disabled={loading}
    />
    Озвучить сказку (женский голос)
  </label>

  {audioUrl && (
    <div style={{ display: 'flex', gap: '5px' }}>
      <audio ref={audioRef} src={audioUrl} />
      <button
        onClick={isPlaying ? stopAudio : playAudio}
        style={{
          padding: '5px 10px',
          background: '#4CAF50',
          color: 'white',
          border: 'none',
          borderRadius: '5px',
          cursor: 'pointer'
        }}
      >
        {isPlaying ? '⏸ Стоп' : '🔊 Слушать'}
      </button>
    </div>
  )}
</div>

          {error && (
            <div style={{ color: '#ff6b6b', marginBottom: '15px', padding: '10px', background: 'rgba(255,255,255,0.9)', borderRadius: '10px' }}>
              {error}
            </div>
          )}

          <div className="story-container" ref={storyRef}>
            {displayedStory ? (
              <div className="story-text">
                <ReactMarkdown>{displayedStory}</ReactMarkdown>
                {isTyping && <span className="typing">|</span>}
              </div>
            ) : (
              <div style={{ color: '#999', textAlign: 'center', marginTop: '50px' }}>
                <p>✨ Здесь появится ваша сказка</p>
                <p>Введите тему и нажмите "Сочинить сказку"</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
