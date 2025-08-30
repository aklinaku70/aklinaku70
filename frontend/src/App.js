import React, { useState, useEffect, useRef } from 'react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [currentUser, setCurrentUser] = useState(null);
  const [chatSession, setChatSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [scenarios, setScenarios] = useState({});
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [selectedLevel, setSelectedLevel] = useState('beginner');
  const [sessionType, setSessionType] = useState('conversation');
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    fetchScenarios();
    // Check for existing user or create demo user
    const existingUser = localStorage.getItem('deutschUser');
    if (existingUser) {
      setCurrentUser(JSON.parse(existingUser));
    } else {
      createDemoUser();
    }
  }, []);

  const fetchScenarios = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/scenarios`);
      const data = await response.json();
      setScenarios(data);
    } catch (error) {
      console.error('Error fetching scenarios:', error);
    }
  };

  const createDemoUser = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/users`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: 'Deutsch Lernender', level: 'beginner' })
      });
      const user = await response.json();
      setCurrentUser(user);
      localStorage.setItem('deutschUser', JSON.stringify(user));
    } catch (error) {
      console.error('Error creating user:', error);
    }
  };

  const startNewSession = async () => {
    if (!currentUser) return;
    
    try {
      const sessionData = {
        user_id: currentUser.id,
        session_type: sessionType,
        scenario: selectedScenario,
        level: selectedLevel
      };
      
      const response = await fetch(`${BACKEND_URL}/api/sessions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(sessionData)
      });
      
      const session = await response.json();
      setChatSession(session);
      setMessages([]);
      
      // Add welcome message based on session type
      const welcomeMessage = getWelcomeMessage(sessionType, selectedScenario, selectedLevel);
      setMessages([{
        id: 'welcome',
        content: welcomeMessage,
        is_user: false,
        timestamp: new Date().toISOString()
      }]);
      
    } catch (error) {
      console.error('Error starting session:', error);
    }
  };

  const getWelcomeMessage = (type, scenario, level) => {
    const levelGreeting = {
      beginner: 'Hallo! Willkommen beim Deutschlernen. Ich spreche langsam und einfach mit dir.',
      intermediate: 'Hallo! Schön, dass du hier bist. Lass uns auf Deutsch sprechen!',
      advanced: 'Guten Tag! Freut mich, mit einem fortgeschrittenen Deutschlernenden zu sprechen.'
    };
    
    if (type === 'call_training' && scenario) {
      const scenarioIntro = {
        restaurant: 'Willkommen in unserem Restaurant! Wie kann ich Ihnen helfen?',
        job_interview: 'Guten Tag! Vielen Dank, dass Sie zu diesem Vorstellungsgespräch gekommen sind.',
        customer_service: 'Hallo! Hier ist der Kundenservice. Wie kann ich Ihnen heute helfen?',
        phone_call: 'Hallo! Schön, dass Sie anrufen. Wie geht es Ihnen?'
      };
      return scenarioIntro[scenario] || levelGreeting[level];
    }
    
    return levelGreeting[level];
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || !chatSession || loading) return;
    
    setLoading(true);
    const userMessage = {
      id: Date.now().toString(),
      content: inputMessage,
      is_user: true,
      timestamp: new Date().toISOString()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    
    try {
      const response = await fetch(`${BACKEND_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: chatSession.id,
          user_id: currentUser.id,
          content: inputMessage
        })
      });
      
      const data = await response.json();
      
      const aiMessage = {
        id: Date.now().toString() + '_ai',
        content: data.response,
        is_user: false,
        timestamp: new Date().toISOString(),
        feedback: data.feedback,
        suggestions: data.suggestions
      };
      
      setMessages(prev => [...prev, aiMessage]);
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        id: Date.now().toString() + '_error',
        content: 'Entschuldigung, es gab einen Fehler. Bitte versuchen Sie es erneut.',
        is_user: false,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    }
    
    setLoading(false);
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  if (!currentUser) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Lade Smart Deutsch...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-lg border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <div className="flex items-center">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-indigo-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-lg">SD</span>
              </div>
              <h1 className="ml-3 text-2xl font-bold text-gray-900">Smart Deutsch</h1>
            </div>
            <div className="text-right">
              <p className="text-sm text-gray-600">Willkommen, {currentUser.name}</p>
              <p className="text-xs text-blue-600 capitalize">Level: {selectedLevel}</p>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {!chatSession ? (
          /* Session Setup */
          <div className="max-w-2xl mx-auto">
            <div className="bg-white rounded-2xl shadow-xl p-8">
              <h2 className="text-3xl font-bold text-center text-gray-900 mb-8">
                Wähle dein Deutsch-Training
              </h2>
              
              {/* Level Selection */}
              <div className="mb-8">
                <label className="block text-sm font-semibold text-gray-700 mb-3">
                  Dein Sprachniveau:
                </label>
                <div className="grid grid-cols-3 gap-3">
                  {['beginner', 'intermediate', 'advanced'].map((level) => (
                    <button
                      key={level}
                      onClick={() => setSelectedLevel(level)}
                      className={`p-3 rounded-lg text-center capitalize transition-all duration-200 ${
                        selectedLevel === level
                          ? 'bg-blue-500 text-white shadow-lg transform scale-105'
                          : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                      }`}
                    >
                      {level === 'beginner' ? 'Anfänger' : 
                       level === 'intermediate' ? 'Mittelstufe' : 'Fortgeschritten'}
                    </button>
                  ))}
                </div>
              </div>

              {/* Session Type Selection */}
              <div className="mb-8">
                <label className="block text-sm font-semibold text-gray-700 mb-3">
                  Trainingsart:
                </label>
                <div className="space-y-3">
                  <button
                    onClick={() => {setSessionType('conversation'); setSelectedScenario(null);}}
                    className={`w-full p-4 rounded-xl text-left transition-all duration-200 ${
                      sessionType === 'conversation'
                        ? 'bg-blue-50 border-2 border-blue-500 text-blue-900'
                        : 'bg-gray-50 border-2 border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <h3 className="font-semibold">💬 Freies Gespräch</h3>
                    <p className="text-sm text-gray-600 mt-1">Natürliche Unterhaltung auf Deutsch</p>
                  </button>
                  
                  <button
                    onClick={() => setSessionType('call_training')}
                    className={`w-full p-4 rounded-xl text-left transition-all duration-200 ${
                      sessionType === 'call_training'
                        ? 'bg-green-50 border-2 border-green-500 text-green-900'
                        : 'bg-gray-50 border-2 border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <h3 className="font-semibold">📞 Call-Agent Training</h3>
                    <p className="text-sm text-gray-600 mt-1">Simulierte Telefongespräche und Rollenspiele</p>
                  </button>
                </div>
              </div>

              {/* Scenario Selection for Call Training */}
              {sessionType === 'call_training' && scenarios.call_training && (
                <div className="mb-8">
                  <label className="block text-sm font-semibold text-gray-700 mb-3">
                    Wähle ein Szenario:
                  </label>
                  <div className="grid grid-cols-2 gap-3">
                    {Object.entries(scenarios.call_training.scenarios).map(([key, scenario]) => (
                      <button
                        key={key}
                        onClick={() => setSelectedScenario(key)}
                        className={`p-4 rounded-lg text-center transition-all duration-200 ${
                          selectedScenario === key
                            ? 'bg-green-500 text-white shadow-lg'
                            : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                        }`}
                      >
                        <h4 className="font-semibold text-sm">{scenario.name}</h4>
                        <p className="text-xs mt-1 opacity-80">{scenario.description}</p>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <button
                onClick={startNewSession}
                disabled={sessionType === 'call_training' && !selectedScenario}
                className="w-full bg-gradient-to-r from-blue-500 to-indigo-600 text-white py-4 rounded-xl font-semibold text-lg hover:from-blue-600 hover:to-indigo-700 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed transform hover:scale-105 shadow-lg"
              >
                Training starten
              </button>
            </div>
          </div>
        ) : (
          /* Chat Interface */
          <div className="max-w-4xl mx-auto">
            <div className="bg-white rounded-2xl shadow-xl overflow-hidden">
              {/* Chat Header */}
              <div className="bg-gradient-to-r from-blue-500 to-indigo-600 text-white p-4">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="text-lg font-semibold">
                      {sessionType === 'call_training' && selectedScenario
                        ? scenarios.call_training?.scenarios[selectedScenario]?.name
                        : 'Freies Gespräch'}
                    </h3>
                    <p className="text-blue-100 text-sm">
                      Level: {selectedLevel === 'beginner' ? 'Anfänger' : 
                              selectedLevel === 'intermediate' ? 'Mittelstufe' : 'Fortgeschritten'}
                    </p>
                  </div>
                  <button
                    onClick={() => setChatSession(null)}
                    className="bg-white bg-opacity-20 hover:bg-opacity-30 px-4 py-2 rounded-lg text-sm transition-all duration-200"
                  >
                    Neues Training
                  </button>
                </div>
              </div>

              {/* Messages */}
              <div className="h-96 overflow-y-auto p-6 space-y-4 bg-gray-50">
                {messages.map((message) => (
                  <div key={message.id} className={`flex ${message.is_user ? 'justify-end' : 'justify-start'}`}>
                    <div className={`max-w-xs lg:max-w-md px-4 py-3 rounded-2xl ${
                      message.is_user
                        ? 'bg-blue-500 text-white'
                        : 'bg-white text-gray-800 shadow-md border border-gray-200'
                    }`}>
                      <p className="text-sm">{message.content}</p>
                      {message.suggestions && message.suggestions.length > 0 && (
                        <div className="mt-3 pt-3 border-t border-gray-200">
                          <p className="text-xs text-gray-600 mb-2">💡 Tipps:</p>
                          {message.suggestions.slice(0, 2).map((suggestion, idx) => (
                            <p key={idx} className="text-xs text-blue-600 bg-blue-50 px-2 py-1 rounded mb-1">
                              {suggestion}
                            </p>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {loading && (
                  <div className="flex justify-start">
                    <div className="bg-white text-gray-800 shadow-md border border-gray-200 px-4 py-3 rounded-2xl">
                      <div className="flex space-x-1">
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                        <div className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                      </div>
                    </div>
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>

              {/* Input */}
              <div className="p-4 border-t border-gray-200 bg-white">
                <div className="flex space-x-3">
                  <textarea
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    onKeyPress={handleKeyPress}
                    placeholder="Schreibe auf Deutsch..."
                    className="flex-1 px-4 py-3 border border-gray-300 rounded-xl focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
                    rows="2"
                    disabled={loading}
                  />
                  <button
                    onClick={sendMessage}
                    disabled={loading || !inputMessage.trim()}
                    className="bg-gradient-to-r from-blue-500 to-indigo-600 text-white px-6 py-3 rounded-xl hover:from-blue-600 hover:to-indigo-700 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed font-semibold"
                  >
                    Senden
                  </button>
                </div>
                <p className="text-xs text-gray-500 mt-2 text-center">
                  Drücke Enter zum Senden • Shift+Enter für neue Zeile
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;