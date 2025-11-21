import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import Home from './components/Home';
import Discover from './components/Discover';
import About from './components/About';

function App() {
  return (
    <Router>
      <div className="min-h-screen bg-gray-900 text-white">
        <nav className="bg-gray-800 p-4">
          <div className="container mx-auto flex justify-between items-center">
            <Link to="/" className="text-xl font-bold">RAGseek</Link>
            <div className="space-x-6">
              <Link to="/" className="hover:text-blue-400 transition-colors">Home</Link>
              <Link to="/discover" className="hover:text-blue-400 transition-colors">Discover</Link>
              <Link to="/about" className="hover:text-blue-400 transition-colors">About</Link>
            </div>
          </div>
        </nav>

        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/discover" element={<Discover />} />
          <Route path="/about" element={<About />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;