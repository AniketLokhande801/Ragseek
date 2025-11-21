import feedparser
import requests
from pymongo import MongoClient
import gridfs
from PIL import Image
import io
import hashlib
import time
from datetime import datetime
import re
from bs4 import BeautifulSoup
from urllib.parse import urlparse

# MongoDB connection
client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
db = client["rss_data"]
collection = db["rss_coll"]
fs = gridfs.GridFS(db, collection="image_coll")

def extract_image_from_rss(entry):
    """Extract image URL from RSS entry"""
    # Check for media content
    if 'media_content' in entry:
        for media in entry.media_content:
            if 'url' in media and media.url.endswith(('jpg', 'jpeg', 'png', 'gif')):
                return media.url
    
    # Check for media thumbnail
    if 'media_thumbnail' in entry:
        for thumbnail in entry.media_thumbnail:
            if 'url' in thumbnail:
                return thumbnail.url
    
    # Check for enclosures
    if 'links' in entry:
        for link in entry.links:
            if link.get('type', '').startswith('image/'):
                return link.href
    
    # Try to find image in content
    if 'content' in entry:
        for content in entry.content:
            if 'value' in content:
                # Use regex to find img src
                img_matches = re.findall(r'<img[^>]+src="([^">]+)', content.value)
                if img_matches:
                    return img_matches[0]
    
    # Try description
    if 'description' in entry:
        img_matches = re.findall(r'<img[^>]+src="([^">]+)', entry.description)
        if img_matches:
            return img_matches[0]
    
    return None

def download_image(url):
    """Download image from URL"""
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            return response.content
        return None
    except Exception as e:
        print(f"Error downloading image from {url}: {e}")
        return None

def extract_images_from_rss_content(content, entry_link):
    """Extract image URLs from RSS entry content"""
    images = []
    try:
        # Parse HTML content
        soup = BeautifulSoup(content, 'html.parser')
        
        # Find all image tags
        img_tags = soup.find_all('img')
        
        for img in img_tags:
            src = img.get('src')
            if src:
                # Handle relative URLs
                if src.startswith('/'):
                    # Extract domain from entry link
                    parsed_url = urlparse(entry_link)
                    base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                    src = base_url + src
                
                # Download image
                try:
                    response = requests.get(src, timeout=5)
                    if response.status_code == 200:
                        images.append({
                            'url': src,
                            'data': response.content,
                            'content_type': response.headers.get('Content-Type', 'image/jpeg')
                        })
                except Exception as e:
                    print(f"Error downloading image from {src}: {e}")
    
    except Exception as e:
        print(f"Error extracting images from RSS content: {e}")
    
    return images

def process_rss_feeds():
    """Process RSS feeds, extract text and images"""
    # List of RSS feed URLs
    rss_urls = [
        "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
        "https://feeds.feedburner.com/ndtvnews-top-stories",
        "https://www.espncricinfo.com/rss/content/story/feeds/0.xml",
        "https://sports.ndtv.com/rss/cricket"
    ]
    
    new_entries = 0
    new_images = 0
    
    for url in rss_urls:
        try:
            print(f"Processing feed: {url}")
            feed = feedparser.parse(url)
            
            for entry in feed.entries:
                # Create a unique ID for this entry
                entry_id = hashlib.md5(entry.link.encode()).hexdigest()
                
                # Check if already in database
                if collection.find_one({"_id": entry_id}):
                    continue
                
                # Check if already has images
                existing_doc = collection.find_one({"_id": entry_id})
                if existing_doc and 'images' in existing_doc and existing_doc['images']:
                    print(f"Entry {entry_id} already has images, skipping image extraction")
                    continue
                
                # Extract data
                title = entry.title if 'title' in entry else 'No title'
                content = entry.description if 'description' in entry else ''
                if 'content' in entry and entry.content:
                    content = entry.content[0].value
                
                # Process publication date
                published = entry.published if 'published' in entry else datetime.now().isoformat()
                
                # Extract and store images from entry content
                if 'content' in entry and entry.content:
                    content = entry.content[0].value if isinstance(entry.content, list) else entry.content
                    images = extract_images_from_rss_content(content, entry.link)
                    
                    # Add an index counter for image filenames
                    for i, img in enumerate(images):
                        try:
                            # Now 'i' is properly defined
                            image_id = fs.put(
                                img['data'],
                                filename=f"rss_image_{entry_id}_{i}.jpg",
                                content_type=img['content_type'],
                                source='rss',
                                entry_id=entry_id,
                                source_url=entry.link,
                                source_title=entry.title
                            )
                            
                            # Store reference to image in RSS entry
                            collection.update_one(
                                {'_id': entry_id},
                                {'$push': {'images': str(image_id)}}
                            )
                            
                            new_images += 1
                        except Exception as e:
                            print(f"Error storing image from RSS: {e}")
                
                # Store in MongoDB
                doc = {
                    "_id": entry_id,
                    "title": title,
                    "link": entry.link,
                    "content": content,
                    "published": published,
                    "source": feed.feed.title if 'title' in feed.feed else url,
                    "created_at": datetime.now().isoformat()
                }
                collection.insert_one(doc)
                new_entries += 1
                
        except Exception as e:
            print(f"Error processing feed {url}: {e}")
    
    return {"new_entries": new_entries, "new_images": new_images}

if __name__ == "__main__":
    result = process_rss_feeds()
    print(f"Added {result['new_entries']} new entries and {result['new_images']} new images") 