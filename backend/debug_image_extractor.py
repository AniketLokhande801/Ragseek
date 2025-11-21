import os
import sys
import traceback
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient
import gridfs
from bson.objectid import ObjectId
from PIL import Image
import io
from urllib.parse import urlparse, urljoin
import time
import random
import re

def debug_extract_images():
    """Debug image extraction issues"""
    try:
        # Connect to MongoDB
        client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        db = client["rss_data"]
        rss_coll = db["rss_coll"]
        fs = gridfs.GridFS(db, collection="image_coll")
        
        # Get a sample of 10 entries for testing
        entries = list(rss_coll.find({}).limit(10))
        print(f"Selected {len(entries)} sample entries for testing")
        
        total_images_stored = 0
        
        # Set more realistic browser headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Connection': 'keep-alive',
            'DNT': '1',  # Do Not Track
            'Upgrade-Insecure-Requests': '1'
        }
        
        # Try different extraction methods
        for idx, entry in enumerate(entries):
            print(f"\n===== Processing entry {idx+1}/{len(entries)}: {entry.get('title', 'Untitled')} =====")
            article_url = entry.get('link', '')
            
            if not article_url:
                print("No article URL, skipping")
                continue
            
            print(f"Article URL: {article_url}")
            
            # METHOD 1: Use og:image and twitter:image meta tags
            print("\n-- METHOD 1: Extract from OG and Twitter meta tags --")
            try:
                response = requests.get(article_url, headers=headers, timeout=15)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Save the HTML for debugging (to a file)
                    with open(f"debug_html_{idx}.html", "w", encoding="utf-8") as f:
                        f.write(str(soup))
                    
                    # Extract meta tags
                    og_image = soup.find('meta', property='og:image')
                    twitter_image = soup.find('meta', property='twitter:image')
                    
                    image_urls = []
                    
                    if og_image and og_image.get('content'):
                        image_urls.append(og_image.get('content'))
                        print(f"Found og:image: {og_image.get('content')}")
                    
                    if twitter_image and twitter_image.get('content'):
                        image_urls.append(twitter_image.get('content'))
                        print(f"Found twitter:image: {twitter_image.get('content')}")
                    
                    # Download images from meta tags
                    for img_url in image_urls:
                        try:
                            img_response = requests.get(img_url, headers=headers, timeout=10)
                            if img_response.status_code == 200:
                                try:
                                    image_data = img_response.content
                                    Image.open(io.BytesIO(image_data))  # Validate it's an image
                                    
                                    # Store in GridFS
                                    image_id = fs.put(
                                        image_data,
                                        filename=f"meta_image_{entry['_id']}_{random.randint(1000, 9999)}.jpg",
                                        content_type=img_response.headers.get('Content-Type', 'image/jpeg'),
                                        source='rss',
                                        entry_id=str(entry['_id']),
                                        source_url=article_url,
                                        source_title=entry.get('title', 'Unknown')
                                    )
                                    
                                    # Update the entry with this image
                                    existing_images = entry.get('images', [])
                                    if not existing_images:
                                        existing_images = []
                                    
                                    existing_images.append(str(image_id))
                                    rss_coll.update_one(
                                        {"_id": entry["_id"]},
                                        {"$set": {"images": existing_images}}
                                    )
                                    
                                    total_images_stored += 1
                                    print(f"✓ Successfully stored meta tag image: {image_id}")
                                    
                                except Exception as e:
                                    print(f"× Error processing meta image: {e}")
                            else:
                                print(f"× Failed to download meta image: HTTP {img_response.status_code}")
                        except Exception as e:
                            print(f"× Error downloading meta image: {e}")
                else:
                    print(f"× Failed to fetch article: HTTP {response.status_code}")
            except Exception as e:
                print(f"× Error processing meta tags: {e}")
            
            # METHOD 2: Extract from image tags directly
            print("\n-- METHOD 2: Extract from image tags --")
            try:
                # We already have the soup from Method 1
                if 'soup' not in locals():
                    response = requests.get(article_url, headers=headers, timeout=15)
                    if response.status_code != 200:
                        print(f"× Failed to fetch article: HTTP {response.status_code}")
                        continue
                    soup = BeautifulSoup(response.content, 'html.parser')
                
                # Find all img tags
                img_tags = soup.find_all('img')
                print(f"Found {len(img_tags)} img tags")
                
                if len(img_tags) > 0:
                    # Print details of first 5 images for debugging
                    for i, img in enumerate(img_tags[:5]):
                        print(f"Image {i+1} src: {img.get('src')}")
                        print(f"Image {i+1} data-src: {img.get('data-src')}")
                        print(f"Image {i+1} class: {img.get('class')}")
                        print(f"Image {i+1} alt: {img.get('alt')}")
                        print("-" * 40)
                
                # Find large images (likely article images, not icons)
                potential_images = []
                for img in img_tags:
                    src = img.get('src') or img.get('data-src')
                    if not src:
                        continue
                        
                    # Skip small images, social icons, etc.
                    width = img.get('width')
                    height = img.get('height')
                    
                    # Skip obvious icons/small images
                    skip_patterns = ['icon', 'logo', 'pixel', 'avatar', 'thumb']
                    if any(pattern in str(src).lower() for pattern in skip_patterns):
                        continue
                        
                    # If width/height are specified, check size
                    if width and height:
                        try:
                            if int(width) < 300 or int(height) < 200:
                                continue
                        except:
                            pass
                    
                    # Make relative URLs absolute
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        parsed_url = urlparse(article_url)
                        base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                        src = urljoin(base, src)
                    
                    potential_images.append(src)
                
                print(f"Found {len(potential_images)} potential article images")
                
                # Download top 3 largest images
                for img_url in potential_images[:3]:
                    try:
                        print(f"Downloading: {img_url}")
                        img_response = requests.get(img_url, headers=headers, timeout=10)
                        if img_response.status_code == 200:
                            try:
                                image_data = img_response.content
                                img = Image.open(io.BytesIO(image_data))
                                
                                # Skip very small images
                                if img.width < 300 or img.height < 200:
                                    print(f"× Image too small: {img.width}x{img.height}")
                                    continue
                                    
                                print(f"✓ Valid image: {img.width}x{img.height}")
                                
                                # Store in GridFS
                                image_id = fs.put(
                                    image_data,
                                    filename=f"img_tag_{entry['_id']}_{random.randint(1000, 9999)}.jpg",
                                    content_type=img_response.headers.get('Content-Type', 'image/jpeg'),
                                    source='rss',
                                    entry_id=str(entry['_id']),
                                    source_url=article_url,
                                    source_title=entry.get('title', 'Unknown')
                                )
                                
                                # Update the entry with this image
                                existing_images = entry.get('images', [])
                                if not existing_images:
                                    existing_images = []
                                
                                existing_images.append(str(image_id))
                                rss_coll.update_one(
                                    {"_id": entry["_id"]},
                                    {"$set": {"images": existing_images}}
                                )
                                
                                total_images_stored += 1
                                print(f"✓ Successfully stored image tag image: {image_id}")
                                
                            except Exception as e:
                                print(f"× Error processing image: {e}")
                        else:
                            print(f"× Failed to download image: HTTP {img_response.status_code}")
                    except Exception as e:
                        print(f"× Error downloading image: {e}")
            except Exception as e:
                print(f"× Error extracting from image tags: {e}")
            
            # METHOD 3: Extract image URLs from STYLE attributes and inline CSS
            print("\n-- METHOD 3: Extract from CSS/style attributes --")
            try:
                if 'soup' not in locals():
                    response = requests.get(article_url, headers=headers, timeout=15)
                    if response.status_code != 200:
                        print(f"× Failed to fetch article: HTTP {response.status_code}")
                        continue
                    soup = BeautifulSoup(response.content, 'html.parser')
                
                # Look for elements with background-image in style
                style_images = []
                
                # Find elements with inline style containing background-image
                elements_with_style = soup.find_all(lambda tag: tag.has_attr('style') and 'background-image' in tag['style'])
                print(f"Found {len(elements_with_style)} elements with background-image")
                
                for element in elements_with_style:
                    style = element['style']
                    # Extract URL from background-image: url('...')
                    url_match = re.search(r"background-image:\s*url\(['\"](.*?)['\"]", style)
                    if url_match:
                        img_url = url_match.group(1)
                        # Make relative URLs absolute
                        if img_url.startswith('//'):
                            img_url = 'https:' + img_url
                        elif img_url.startswith('/'):
                            parsed_url = urlparse(article_url)
                            base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                            img_url = urljoin(base, img_url)
                        style_images.append(img_url)
                
                # Also look for div classes that are commonly used for article images
                image_divs = soup.find_all(['div', 'figure'], class_=lambda c: c and any(x in str(c).lower() for x in ['featured', 'article-img', 'hero', 'main-img', 'image', 'photo', 'media']))
                print(f"Found {len(image_divs)} potential image containers")
                
                for div in image_divs:
                    # Check for style attribute
                    if div.has_attr('style') and 'background-image' in div['style']:
                        url_match = re.search(r"background-image:\s*url\(['\"](.*?)['\"]", div['style'])
                        if url_match:
                            img_url = url_match.group(1)
                            # Make relative URLs absolute
                            if img_url.startswith('//'):
                                img_url = 'https:' + img_url
                            elif img_url.startswith('/'):
                                parsed_url = urlparse(article_url)
                                base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                                img_url = urljoin(base, img_url)
                            style_images.append(img_url)
                    
                    # Or check for img child
                    img = div.find('img')
                    if img and (img.get('src') or img.get('data-src')):
                        src = img.get('src') or img.get('data-src')
                        # Make relative URLs absolute
                        if src.startswith('//'):
                            src = 'https:' + src
                        elif src.startswith('/'):
                            parsed_url = urlparse(article_url)
                            base = f"{parsed_url.scheme}://{parsed_url.netloc}"
                            src = urljoin(base, src)
                        style_images.append(src)
                
                # Remove duplicates
                style_images = list(set(style_images))
                print(f"Found {len(style_images)} images from style/CSS")
                
                # Download images
                for img_url in style_images[:3]:  # Limit to 3
                    try:
                        print(f"Downloading: {img_url}")
                        img_response = requests.get(img_url, headers=headers, timeout=10)
                        if img_response.status_code == 200:
                            try:
                                image_data = img_response.content
                                img = Image.open(io.BytesIO(image_data))
                                
                                # Skip very small images
                                if img.width < 300 or img.height < 200:
                                    print(f"× Image too small: {img.width}x{img.height}")
                                    continue
                                    
                                print(f"✓ Valid image: {img.width}x{img.height}")
                                
                                # Store in GridFS
                                image_id = fs.put(
                                    image_data,
                                    filename=f"css_image_{entry['_id']}_{random.randint(1000, 9999)}.jpg",
                                    content_type=img_response.headers.get('Content-Type', 'image/jpeg'),
                                    source='rss',
                                    entry_id=str(entry['_id']),
                                    source_url=article_url,
                                    source_title=entry.get('title', 'Unknown')
                                )
                                
                                # Update the entry with this image
                                existing_images = entry.get('images', [])
                                if not existing_images:
                                    existing_images = []
                                
                                existing_images.append(str(image_id))
                                rss_coll.update_one(
                                    {"_id": entry["_id"]},
                                    {"$set": {"images": existing_images}}
                                )
                                
                                total_images_stored += 1
                                print(f"✓ Successfully stored CSS image: {image_id}")
                                
                            except Exception as e:
                                print(f"× Error processing CSS image: {e}")
                        else:
                            print(f"× Failed to download CSS image: HTTP {img_response.status_code}")
                    except Exception as e:
                        print(f"× Error downloading CSS image: {e}")
            
            except Exception as e:
                print(f"× Error extracting from CSS: {e}")
            
            # Add some delay between articles to be respectful
            print(f"\nCompleted processing article {idx+1}/{len(entries)}")
            print(f"Waiting 2 seconds before next article...")
            time.sleep(2)
        
        print(f"\n===== EXTRACTION COMPLETE =====")
        print(f"Total images stored: {total_images_stored}")
        
        # Verify results
        total_entries_with_images = rss_coll.count_documents({"images": {"$exists": True, "$ne": []}})
        total_images = db["image_coll.files"].count_documents({"source": "rss"})
        
        print(f"Entries with images: {total_entries_with_images}/{rss_coll.count_documents({})}")
        print(f"Total images in GridFS: {total_images}")
        
        return {
            "success": True,
            "images_stored": total_images_stored,
            "entries_with_images": total_entries_with_images,
            "total_images": total_images
        }
        
    except Exception as e:
        print(f"Error in debug image extraction: {e}")
        traceback.print_exc()
        return {"success": False, "error": str(e)}

if __name__ == "__main__":
    print("=== DEBUG IMAGE EXTRACTION ===")
    result = debug_extract_images()
    print("=== DEBUG COMPLETE ===")
    print(f"Success: {result['success']}") 