import React from 'react';

const ImageDebug = ({ relatedImages }) => {
  if (!relatedImages || relatedImages.length === 0) {
    return <div>No image data available</div>;
  }

  return (
    <div style={{ margin: '20px 0', padding: '10px', backgroundColor: '#f0f0f0' }}>
      <h3>Image Debug Information</h3>
      {relatedImages.map((img, index) => (
        <div key={index} style={{ marginBottom: '20px', padding: '10px', border: '1px solid #ccc' }}>
          <h4>Image {index + 1}</h4>
          <pre style={{ overflow: 'auto', maxHeight: '200px' }}>
            {JSON.stringify({
              title: img.title,
              score: img.score,
              imageLength: img.image ? img.image.length : 0,
              imageStart: img.image ? img.image.substring(0, 50) + '...' : 'No image data',
              hasImagePrefix: img.image ? img.image.startsWith('data:image/') : false
            }, null, 2)}
          </pre>
          {img.image && (
            <div>
              <p>Test Image Render:</p>
              <img 
                src={img.image} 
                alt="Debug" 
                style={{ maxWidth: '200px', border: '1px solid red' }} 
              />
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

export default ImageDebug; 