import React, { useEffect } from 'react';
import './RelatedImages.css';

const RelatedImages = ({ relatedImages }) => {
  // Log the incoming data for debugging
  useEffect(() => {
    console.log("Related images data:", relatedImages);
    
    // Check for common issues
    if (relatedImages && relatedImages.length > 0) {
      relatedImages.forEach((img, index) => {
        if (!img.image) {
          console.error(`Image ${index} has no image property`);
        } else if (!img.image.startsWith('data:image/')) {
          console.error(`Image ${index} has invalid image format: ${img.image.substring(0, 50)}...`);
        }
        
        if (img.score === 'NaN%') {
          console.error(`Image ${index} has NaN score`);
        }
      });
    }
  }, [relatedImages]);

  if (!relatedImages || relatedImages.length === 0) {
    return <div className="related-images-container">No related images found</div>;
  }

  // Process the images to fix any issues
  const processedImages = relatedImages.map(img => ({
    ...img,
    // Fix scores that are NaN
    score: img.score === 'NaN%' ? '0.0%' : img.score,
    // Ensure image has proper data URI format
    image: img.image && img.image.startsWith('data:image/') 
      ? img.image 
      : 'https://via.placeholder.com/150?text=Invalid+Image'
  }));

  return (
    <div className="related-images-container">
      <h3>Related Images</h3>
      
      <div className="related-images-grid">
        {processedImages.map((imageData, index) => (
          <div key={index} className="related-image-item">
            <img 
              src={imageData.image} 
              alt={imageData.title || 'Related image'} 
              onError={(e) => {
                console.error("Image failed to load:", imageData.title);
                e.target.src = 'https://via.placeholder.com/150?text=Image+Error';
              }}
            />
            <div className="image-details">
              <p className="image-title">{imageData.title || 'Untitled'}</p>
              <p className="image-score">Score: {imageData.score}</p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default RelatedImages; 