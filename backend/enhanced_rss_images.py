import os
import sys
import traceback
import re
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
from PIL import Image
import io
from urllib.parse import urlparse, urljoin
import feedparser
from time import sleep

def enhanced_rss_image_extraction():
    """More robust approach to extract images from RSS feeds"""
    try:
        # Connect to MongoDB
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        rss_coll = db["rss_coll"]
        fs = gridfs.GridFS(db, collection="image_coll")
        
        # Get all RSS entries
        entries = list(rss_coll.find({}))
        print(f"Found {len(entries)} RSS entries")
        
        total_images_found = 0
        total_images_stored = 0
        
        # Define RSS feed URLs for Times of India
        rss_feeds = [
            "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
            "https://timesofindia.indiatimes.com/rssfeeds/4719148.cms",  # India news
            "https://timesofindia.indiatimes.com/rssfeeds/1898055.cms",  # World news
            "https://timesofindia.indiatimes.com/rssfeeds/1898272.cms",  # Sports
            "https://timesofindia.indiatimes.com/rssfeeds/1898292.cms",  # Cricket
            "https://timesofindia.indiatimes.com/rssfeeds/1898055.cms",  # Business
        ]
        
        # Approach 1: Extract from article pages directly
        print("\n=== APPROACH 1: EXTRACTING FROM ARTICLE PAGES ===")
        for idx, entry in enumerate(entries):
            print(f"\nProcessing entry {idx+1}/{len(entries)}: {entry.get('title', 'Untitled')}")
            article_url = entry.get('link', '')
            
            if not article_url:
                print("  No article URL, skipping")
                continue
                
            try:
                # Step 1: Get the full article HTML
                print(f"  Fetching article page: {article_url}")
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
                }
                response = requests.get(article_url, headers=headers, timeout=15)
                
                if response.status_code != 200:
                    print(f"  Failed to fetch article: HTTP {response.status_code}")
                    continue
                    
                # Step 2: Parse HTML and find all images
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find all potential image elements with multiple approaches
                img_tags = soup.find_all('img')
                print(f"  Found {len(img_tags)} image tags in article HTML")
                
                # Also look for figure elements which often contain featured images
                figure_tags = soup.find_all('figure')
                print(f"  Found {len(figure_tags)} figure tags")
                
                # Look for meta tags with image URLs
                meta_image_tags = soup.find_all('meta', property=['og:image', 'twitter:image'])
                print(f"  Found {len(meta_image_tags)} meta image tags")
                
                # Collect image URLs from all sources
                image_urls = []
                
                # Process regular img tags
                for img in img_tags:
                    src = img.get('src', img.get('data-src', ''))
                    if src and ('timesofindia' in src or src.startswith('/')):
                        # Skip tiny images, icons, etc.
                        width = img.get('width')
                        height = img.get('height')
                        if width and height and (int(width) < 200 or int(height) < 200):
                            continue
                            
                        # Convert relative URLs to absolute
                        if src.startswith('/'):
                            parsed_url = urlparse(article_url)
                            base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                            src = urljoin(base, src)
                            
                        image_urls.append(src)
                
                # Process figure tags
                for figure in figure_tags:
                    img = figure.find('img')
                    if img:
                        src = img.get('src', img.get('data-src', ''))
                        if src:
                            # Convert relative URLs to absolute
                            if src.startswith('/'):
                                parsed_url = urlparse(article_url)
                                base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                                src = urljoin(base, src)
                                
                            image_urls.append(src)
                
                # Process meta tags
                for meta in meta_image_tags:
                    content = meta.get('content', '')
                    if content:
                        image_urls.append(content)
                
                # Remove duplicates
                image_urls = list(set(image_urls))
                print(f"  Found {len(image_urls)} unique image URLs")
                
                # Download and store main images
                image_ids = []
                for i, img_url in enumerate(image_urls):
                    try:
                        print(f"  Downloading image {i+1}/{len(image_urls)}: {img_url}")
                        img_response = requests.get(img_url, headers=headers, timeout=10)
                        
                        if img_response.status_code == 200:
                            try:
                                # Validate it's a real image
                                image_data = img_response.content
                                img_obj = Image.open(io.BytesIO(image_data))
                                
                                # Skip small images
                                if img_obj.width < 300 or img_obj.height < 200:
                                    print(f"    Image too small ({img_obj.width}x{img_obj.height}), skipping")
                                    continue
                                
                                # Store in GridFS
                                image_id = fs.put(
                                    image_data,
                                    filename=f"article_image_{entry['_id']}_{i}.jpg",
                                    content_type=img_response.headers.get('Content-Type', 'image/jpeg'),
                                    source='rss',
                                    entry_id=str(entry['_id']),
                                    source_url=article_url,
                                    source_title=entry.get('title', 'Unknown')
                                )
                                
                                image_ids.append(str(image_id))
                                total_images_stored += 1
                                print(f"    Stored as image ID: {image_id}")
                                
                                # Limit to 3 images per article
                                if len(image_ids) >= 3:
                                    break
                                    
                            except Exception as e:
                                print(f"    Not a valid image: {e}")
                                
                        else:
                            print(f"    Failed to download: HTTP {img_response.status_code}")
                            
                    except Exception as e:
                        print(f"    Error downloading: {e}")
                
                # Update RSS entry with image IDs
                if image_ids:
                    total_images_found += len(image_ids)
                    rss_coll.update_one(
                        {"_id": entry["_id"]},
                        {"$set": {"images": image_ids}}
                    )
                    print(f"  Updated entry with {len(image_ids)} images")
                    
                # Be nice to the server
                sleep(1)
                
            except Exception as e:
                print(f"  Error processing article {article_url}: {e}")
        
        # Approach 2: Parse RSS feeds directly for media content
        print("\n=== APPROACH 2: EXTRACTING FROM RSS FEEDS DIRECTLY ===")
        for feed_url in rss_feeds:
            try:
                print(f"\nProcessing RSS feed: {feed_url}")
                feed = feedparser.parse(feed_url)
                
                print(f"Found {len(feed.entries)} entries in feed")
                for entry in feed.entries:
                    # Create a unique ID for this entry
                    entry_id = entry.link.split('/')[-1].split('.')[0]
                    
                    # Check if we already have this entry
                    existing = rss_coll.find_one({"link": entry.link})
                    if not existing:
                        print(f"Entry {entry.title} not found in database, skipping")
                        continue
                        
                    # Check if it already has images
                    if existing.get('images') and len(existing.get('images')) > 0:
                        print(f"Entry {entry.title} already has images, skipping")
                        continue
                    
                    print(f"Processing entry: {entry.title}")
                    
                    # Look for media content
                    image_urls = []
                    
                    # Method 1: Check for media_content
                    if hasattr(entry, 'media_content'):
                        for media in entry.media_content:
                            if 'url' in media:
                                image_urls.append(media['url'])
                                
                    # Method 2: Check for media_thumbnail
                    if hasattr(entry, 'media_thumbnail'):
                        for thumb in entry.media_thumbnail:
                            if 'url' in thumb:
                                image_urls.append(thumb['url'])
                                
                    # Method 3: Check for enclosures
                    if hasattr(entry, 'links'):
                        for link in entry.links:
                            if link.get('type', '').startswith('image/'):
                                image_urls.append(link.href)
                    
                    # Remove duplicates
                    image_urls = list(set(image_urls))
                    print(f"  Found {len(image_urls)} images in RSS entry")
                    
                    # Download and store the images
                    image_ids = []
                    for i, img_url in enumerate(image_urls):
                        try:
                            print(f"  Downloading image {i+1}/{len(image_urls)}: {img_url}")
                            img_response = requests.get(img_url, timeout=10)
                            
                            if img_response.status_code == 200:
                                try:
                                    # Validate it's a real image
                                    image_data = img_response.content
                                    img_obj = Image.open(io.BytesIO(image_data))
                                    
                                    # Skip small images
                                    if img_obj.width < 200 or img_obj.height < 200:
                                        print(f"    Image too small ({img_obj.width}x{img_obj.height}), skipping")
                                        continue
                                    
                                    # Store in GridFS
                                    image_id = fs.put(
                                        image_data,
                                        filename=f"rss_direct_image_{existing['_id']}_{i}.jpg",
                                        content_type=img_response.headers.get('Content-Type', 'image/jpeg'),
                                        source='rss',
                                        entry_id=str(existing['_id']),
                                        source_url=entry.link,
                                        source_title=entry.title
                                    )
                                    
                                    image_ids.append(str(image_id))
                                    total_images_stored += 1
                                    print(f"    Stored as image ID: {image_id}")
                                    
                                except Exception as e:
                                    print(f"    Not a valid image: {e}")
                                    
                            else:
                                print(f"    Failed to download: HTTP {img_response.status_code}")
                                
                        except Exception as e:
                            print(f"    Error downloading: {e}")
                    
                    # Update RSS entry with image IDs
                    if image_ids:
                        total_images_found += len(image_ids)
                        rss_coll.update_one(
                            {"_id": existing["_id"]},
                            {"$set": {"images": image_ids}}
                        )
                        print(f"  Updated entry with {len(image_ids)} images")
                
            except Exception as e:
                print(f"Error processing RSS feed {feed_url}: {e}")
        
        print(f"\nCompleted processing {len(entries)} RSS entries")
        print(f"Total images found: {total_images_found}")
        print(f"Total images stored: {total_images_stored}")
        
        return {
            "success": True,
            "entries_processed": len(entries),
            "images_stored": total_images_stored
        }
        
    except Exception as e:
        print(f"Error in enhanced RSS image extraction: {e}")
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("=== ENHANCED RSS IMAGE EXTRACTION ===")
    result = enhanced_rss_image_extraction()
    print("=== EXTRACTION COMPLETE ===")
    print(f"Success: {result['success']}") 