import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';

function Discover() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    
    setLoading(true);
    try {
      const response = await fetch('http://127.0.0.1:8000/api/ask', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ question: query }),
      });

      const data = await response.json();
      
      // Create new result object with the response data
      const newResult = {
        id: Date.now(),
        question: query,
        answer: data.answer,
        confidence: data.confidence,
        source_title: data.source_title,
        source_url: data.source_url,
        relevant_chunks: data.relevant_chunks,
        timestamp: new Date().toISOString()
      };
      
      setResults(prev => [newResult, ...prev]);
      setQuery('');
    } catch (error) {
      console.error('Error:', error);
      // Add error result to show the user
      const errorResult = {
        id: Date.now(),
        question: query,
        answer: "Sorry, there was an error processing your request.",
        timestamp: new Date().toISOString(),
        isError: true
      };
      setResults(prev => [errorResult, ...prev]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      {/* Results Area */}
      <div className="flex-1 overflow-y-auto p-4">
        <AnimatePresence>
          {results.map((result) => (
            <motion.div
              key={result.id}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="mb-6"
            >
              <div className="bg-gray-800/50 backdrop-blur-sm rounded-lg p-6 shadow-lg border border-gray-700">
                <div className="flex items-start justify-between mb-4">
                  <div className="flex items-center space-x-2">
                    <div className="w-2 h-2 bg-blue-400 rounded-full"></div>
                    <h3 className="text-lg font-semibold text-gray-200">{result.question}</h3>
                  </div>
                  <span className="text-xs text-gray-400">
                    {new Date(result.timestamp).toLocaleTimeString()}
                  </span>
                </div>
                
                {/* Answer Section */}
                <div className="text-gray-300 ml-4">
                  <p className="mb-3">{result.answer}</p>
                  
                  {/* Show confidence and source if not an error */}
                  {!result.isError && (
                    <div className="text-sm text-gray-400 mt-2">
                      {result.confidence && (
                        <p>Confidence: {(result.confidence * 100).toFixed(1)}%</p>
                      )}
                      {result.source_url && (
                        <p>
                          Source: <a 
                            href={result.source_url} 
                            target="_blank" 
                            rel="noopener noreferrer" 
                            className="text-blue-400 hover:underline"
                          >
                            {result.source_title}
                          </a>
                        </p>
                      )}
                    </div>
                  )}

                  {/* Relevant Chunks */}
                  {result.relevant_chunks && result.relevant_chunks.length > 0 && (
                    <div className="mt-4">
                      <h4 className="text-sm font-semibold text-gray-400 mb-2">Relevant Context:</h4>
                      {result.relevant_chunks.map((chunk, index) => (
                        <div key={index} className="text-sm bg-gray-700/50 p-3 rounded-lg mb-2">
                          <p className="text-gray-300">{chunk.text}</p>
                          <a 
                            href={chunk.url} 
                            target="_blank" 
                            rel="noopener noreferrer"
                            className="text-blue-400 hover:underline text-xs mt-1 block"
                          >
                            Source: {chunk.source}
                          </a>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      {/* Query Input Area */}
      <div className="p-4 bg-gray-900/50 backdrop-blur-sm border-t border-gray-800">
        <form onSubmit={handleSubmit} className="max-w-4xl mx-auto">
          <div className="relative group">
            <motion.div
              className="absolute -inset-0.5 bg-gradient-to-r from-blue-500 to-purple-500 rounded-lg blur opacity-30 group-hover:opacity-100 transition duration-1000 group-hover:duration-200"
              animate={{
                background: [
                  "linear-gradient(to right, #3B82F6, #8B5CF6)",
                  "linear-gradient(to right, #8B5CF6, #3B82F6)",
                  "linear-gradient(to right, #3B82F6, #8B5CF6)",
                ],
              }}
              transition={{
                duration: 4,
                repeat: Infinity,
                ease: "linear",
              }}
            />
            <div className="relative flex">
              <textarea
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask your question..."
                className="flex-1 p-4 bg-gray-800 rounded-l-lg focus:outline-none focus:ring-2 focus:ring-blue-500 text-white placeholder-gray-400 resize-none h-[60px] min-h-[60px]"
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSubmit(e);
                  }
                }}
                disabled={loading}
              />
              <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                className="px-6 bg-gradient-to-r from-blue-500 to-purple-500 text-white font-semibold rounded-r-lg relative overflow-hidden disabled:opacity-50"
                type="submit"
                disabled={loading}
              >
                <motion.div
                  className="absolute inset-0 bg-gradient-to-r from-blue-600 to-purple-600"
                  initial={{ x: "100%" }}
                  whileHover={{ x: 0 }}
                  transition={{ duration: 0.3 }}
                />
                <span className="relative z-10">{loading ? 'Sending...' : 'Send'}</span>
              </motion.button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

export default Discover;