import React, { useState, useRef, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, Server, Link, MessageSquare, GitBranch, FileText, Send, Mic, Paperclip, Home, Menu, X, ChevronRight } from 'lucide-react';
import { investigationOptions } from '../mock';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const iconMap = {
  plus: Plus,
  server: Server,
  link: Link,
  'message-square': MessageSquare,
  'git-branch': GitBranch,
  'file-text': FileText
};

const Investigator = () => {
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [investigationType, setInvestigationType] = useState('general');
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    // Initialize session on mount
    initializeSession();
  }, []);

  const initializeSession = async () => {
    try {
      const response = await axios.post(`${API}/chat/new-session`);
      setSessionId(response.data.session_id);
      
      // Add welcome message
      const welcomeMessage = {
        id: '1',
        role: 'assistant',
        content: "Welcome to RakshakAI. I'm your AI-powered cyber investigator. How can I assist you today?",
        timestamp: new Date().toISOString()
      };
      setMessages([welcomeMessage]);
    } catch (error) {
      console.error('Error initializing session:', error);
    }
  };

  const handleSendMessage = async () => {
    if (inputValue.trim() && sessionId) {
      const userMessage = {
        id: Date.now().toString(),
        role: 'user',
        content: inputValue,
        timestamp: new Date().toISOString()
      };
      
      setMessages(prev => [...prev, userMessage]);
      setInputValue('');
      setLoading(true);
      
      try {
        const response = await axios.post(`${API}/chat/investigate`, {
          message: inputValue,
          session_id: sessionId,
          investigation_type: investigationType
        });
        
        const aiMessage = {
          id: response.data.id,
          role: response.data.role,
          content: response.data.content,
          timestamp: response.data.timestamp,
          metadata: response.data.metadata
        };
        
        setMessages(prev => [...prev, aiMessage]);
      } catch (error) {
        console.error('Error sending message:', error);
        const errorMessage = {
          id: Date.now().toString(),
          role: 'assistant',
          content: 'I apologize, but I encountered an error processing your request. Please try again.',
          timestamp: new Date().toISOString()
        };
        setMessages(prev => [...prev, errorMessage]);
      } finally {
        setLoading(false);
      }
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleNewInvestigation = async () => {
    setLoading(true);
    await initializeSession();
    setInvestigationType('general');
    setLoading(false);
  };

  const handleInvestigationType = (type, label) => {
    setInvestigationType(type);
    // Add a system message indicating investigation type change
    const typeMessage = {
      id: Date.now().toString(),
      role: 'assistant',
      content: `Switched to ${label} mode. How can I assist with your ${label.toLowerCase()}?`,
      timestamp: new Date().toISOString()
    };
    setMessages(prev => [...prev, typeMessage]);
  };

  return (
    <div className="h-screen flex bg-black text-white overflow-hidden">
      {/* Sidebar */}
      <div
        className={`${
          sidebarOpen ? 'w-[280px]' : 'w-0'
        } transition-all duration-300 border-r flex flex-col overflow-hidden`}
        style={{ borderColor: 'var(--border-subtle)', background: 'var(--bg-secondary)' }}
      >
        <div className="p-4 border-b" style={{ borderColor: 'var(--border-subtle)' }}>
          <div className="flex items-center gap-2 mb-6">
            <span className="text-lg font-semibold">RakshakAI</span>
          </div>
          
          <button
            onClick={handleNewInvestigation}
            disabled={loading}
            className="w-full btn-primary text-sm h-12"
          >
            <Plus className="w-4 h-4" />
            New Investigation
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-4">
          <div className="space-y-2">
            {[
              { id: 2, label: 'IP Scan', icon: 'server', type: 'ip_scan' },
              { id: 3, label: 'URL Scan', icon: 'link', type: 'url_scan' },
              { id: 4, label: 'Message Analysis', icon: 'message-square', type: 'message_analysis' },
              { id: 5, label: 'Threat Graph', icon: 'git-branch', type: 'general' },
              { id: 6, label: 'Reports', icon: 'file-text', type: 'general' }
            ].map((option) => {
              const IconComponent = iconMap[option.icon];
              return (
                <button
                  key={option.id}
                  onClick={() => handleInvestigationType(option.type, option.label)}
                  className="w-full p-3 flex items-center gap-3 transition-all duration-300 text-left"
                  style={{
                    background: investigationType === option.type ? 'var(--brand-hover)' : 'transparent',
                    color: investigationType === option.type ? 'var(--brand-primary)' : 'var(--text-muted)',
                    border: 'none',
                    borderRadius: '0px'
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'var(--brand-hover)';
                    e.currentTarget.style.color = 'var(--brand-primary)';
                  }}
                  onMouseLeave={(e) => {
                    if (investigationType !== option.type) {
                      e.currentTarget.style.background = 'transparent';
                      e.currentTarget.style.color = 'var(--text-muted)';
                    }
                  }}
                >
                  {IconComponent && <IconComponent className="w-5 h-5" />}
                  <span className="text-sm">{option.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        <div className="p-4 border-t space-y-2" style={{ borderColor: 'var(--border-subtle)' }}>
          <button
            onClick={() => navigate('/')}
            className="w-full p-3 flex items-center gap-3 transition-all duration-300 text-left"
            style={{
              background: 'transparent',
              color: 'var(--text-muted)',
              border: 'none'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = 'var(--brand-hover)';
              e.currentTarget.style.color = 'var(--brand-primary)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = 'transparent';
              e.currentTarget.style.color = 'var(--text-muted)';
            }}
          >
            <Home className="w-5 h-5" />
            <span className="text-sm">Back to Home</span>
          </button>
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="h-[60px] border-b px-6 flex items-center justify-between" style={{ borderColor: 'var(--border-subtle)' }}>
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="p-2 hover:bg-opacity-10 transition-all"
              style={{ background: 'var(--brand-hover)' }}
            >
              {sidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <h2 className="text-lg font-semibold">Cyber Investigation Chat</h2>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs px-3 py-1" style={{ background: 'var(--brand-hover)', color: 'var(--brand-primary)' }}>AI Active</span>
          </div>
        </div>

        {/* Chat Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex gap-4 ${message.role === 'user' ? 'flex-row-reverse' : 'flex-row'}`}
            >
              <div
                className="w-10 h-10 flex items-center justify-center flex-shrink-0"
                style={{
                  background: message.role === 'assistant' ? 'var(--brand-primary)' : 'var(--bg-secondary)',
                  color: message.role === 'assistant' ? '#000' : 'var(--brand-primary)'
                }}
              >
                {message.role === 'assistant' ? 'AI' : 'U'}
              </div>
              <div
                className="max-w-[70%] p-4"
                style={{
                  background: message.role === 'assistant' ? 'var(--bg-secondary)' : 'var(--brand-hover)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '0px'
                }}
              >
                <div 
                  className="body-medium whitespace-pre-wrap"
                  dangerouslySetInnerHTML={{
                    __html: message.content
                      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                      .replace(/\n/g, '<br/>')
                  }}
                />
                {message.metadata && message.metadata.risk_score && (
                  <div className="mt-3 pt-3" style={{ borderTop: '1px solid var(--border-subtle)' }}>
                    <span className="text-xs" style={{ color: 'var(--text-muted)' }}>
                      Risk Score: <span style={{ color: message.metadata.risk_score > 7 ? '#ff4444' : (message.metadata.risk_score > 4 ? '#ffaa00' : 'var(--brand-primary)') }}>
                        {message.metadata.risk_score}/10
                      </span>
                    </span>
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex gap-4">
              <div
                className="w-10 h-10 flex items-center justify-center flex-shrink-0"
                style={{
                  background: 'var(--brand-primary)',
                  color: '#000'
                }}
              >
                AI
              </div>
              <div
                className="max-w-[70%] p-4"
                style={{
                  background: 'var(--bg-secondary)',
                  border: '1px solid var(--border-subtle)',
                  borderRadius: '0px'
                }}
              >
                <p className="body-medium">Analyzing...</p>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-6 border-t" style={{ borderColor: 'var(--border-subtle)' }}>
          <div className="max-w-[900px] mx-auto">
            <div
              className="flex items-end gap-3 p-2"
              style={{
                background: 'var(--bg-secondary)',
                border: '2px solid var(--border-subtle)',
                borderRadius: '0px'
              }}
            >
              <button
                className="p-3 transition-all duration-300"
                style={{ color: 'var(--text-muted)' }}
                onMouseEnter={(e) => (e.currentTarget.style.color = 'var(--brand-primary)')}
                onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--text-muted)')}
              >
                <Paperclip className="w-5 h-5" />
              </button>
              
              <textarea
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Describe your investigation query..."
                className="flex-1 bg-transparent outline-none resize-none body-medium py-3"
                style={{ color: 'var(--text-primary)', minHeight: '24px', maxHeight: '200px' }}
                rows={1}
              />
              
              <button
                className="p-3 transition-all duration-300"
                style={{ color: 'var(--text-muted)' }}
                onMouseEnter={(e) => (e.currentTarget.style.color = 'var(--brand-primary)')}
                onMouseLeave={(e) => (e.currentTarget.style.color = 'var(--text-muted)')}
              >
                <Mic className="w-5 h-5" />
              </button>
              
              <button
                onClick={handleSendMessage}
                className="p-3 transition-all duration-300"
                style={{
                  background: 'var(--brand-primary)',
                  color: '#000',
                  borderRadius: '0px'
                }}
                onMouseEnter={(e) => {
                  e.currentTarget.style.background = 'var(--brand-active)';
                  e.currentTarget.style.transform = 'scale(1.05)';
                }}
                onMouseLeave={(e) => {
                  e.currentTarget.style.background = 'var(--brand-primary)';
                  e.currentTarget.style.transform = 'scale(1)';
                }}
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
            <p className="text-xs mt-2 text-center" style={{ color: 'var(--text-muted)' }}>
              RakshakAI can make mistakes. Verify critical information.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Investigator;