import React from 'react';
import { motion } from 'framer-motion';

function Home() {
  // Animation for rotating circles
  const rotatingAnimation = {
    rotate: 360,
    transition: {
      duration: 20,
      repeat: Infinity,
      ease: "linear"
    }
  };

  // Typewriter animation for the second line
  const text = "Bringing together LLMs and Vector Databases";
  const characters = Array.from(text);

  return (
    <div className="relative container mx-auto px-4 flex flex-col items-center justify-center min-h-[80vh] overflow-hidden">
      {/* Background animated elements */}
      <motion.div
        className="absolute w-96 h-96 bg-blue-500/10 rounded-full blur-3xl"
        animate={{
          scale: [1, 1.2, 1],
          x: [-100, 100, -100],
          y: [-50, 50, -50],
        }}
        transition={{
          duration: 8,
          repeat: Infinity,
          ease: "easeInOut"
        }}
        style={{ top: '10%', left: '20%' }}
      />
      <motion.div
        className="absolute w-96 h-96 bg-purple-500/10 rounded-full blur-3xl"
        animate={{
          scale: [1.2, 1, 1.2],
          x: [100, -100, 100],
          y: [50, -50, 50],
        }}
        transition={{
          duration: 8,
          repeat: Infinity,
          ease: "easeInOut"
        }}
        style={{ bottom: '10%', right: '20%' }}
      />

      {/* Rotating rings */}
      <motion.div
        className="absolute w-[800px] h-[800px] border-2 border-blue-500/20 rounded-full"
        animate={rotatingAnimation}
      />
      <motion.div
        className="absolute w-[600px] h-[600px] border-2 border-purple-500/20 rounded-full"
        animate={{...rotatingAnimation, rotate: -360}}
      />

      {/* Main content */}
      <div className="relative text-center z-10">
        {/* Constant title with subtle animation */}
        <motion.h1 
          className="text-6xl font-bold mb-4 bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-purple-500"
          animate={{
            textShadow: [
              "0 0 8px rgba(66, 153, 225, 0.6)",
              "0 0 16px rgba(66, 153, 225, 0.4)",
              "0 0 8px rgba(66, 153, 225, 0.6)",
            ],
          }}
          transition={{
            duration: 2,
            repeat: Infinity,
            ease: "easeInOut",
          }}
        >
          Welcome to RAGseek
        </motion.h1>

        {/* Typewriter effect for second line */}
        <div className="h-8"> {/* Fixed height container to prevent layout shift */}
          <motion.p className="text-2xl text-gray-300 inline-block">
            {characters.map((char, index) => (
              <motion.span
                key={index}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{
                  duration: 0.3,
                  delay: index * 0.05,
                  repeat: Infinity,
                  repeatDelay: 5, // Wait 5 seconds before repeating
                }}
              >
                {char}
              </motion.span>
            ))}
          </motion.p>
        </div>

        {/* Floating decorative elements */}
        <motion.div
          className="absolute -left-20 -top-20 w-16 h-16 bg-blue-500/20 rounded-full blur-sm"
          animate={{
            y: [-10, 10],
            x: [-10, 10],
            scale: [1, 1.1, 1],
          }}
          transition={{
            duration: 3,
            repeat: Infinity,
            repeatType: "reverse",
          }}
        />
        <motion.div
          className="absolute -right-20 -bottom-20 w-16 h-16 bg-purple-500/20 rounded-full blur-sm"
          animate={{
            y: [10, -10],
            x: [10, -10],
            scale: [1.1, 1, 1.1],
          }}
          transition={{
            duration: 3,
            repeat: Infinity,
            repeatType: "reverse",
          }}
        />
      </div>
    </div>
  );
}

export default Home;