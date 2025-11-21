import feedparser
import requests
from bs4 import BeautifulSoup
from pymongo import MongoClient

rss_feeds = ["https://timesofindia.indiatimes.com/rssfeedstopstories.cms"]

client = MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
db = client["rss_data"]
collection = db["rss_coll"]

def fetch_from_rss():
    articles = []
    for feed_url in rss_feeds:
        feed = feedparser.parse(feed_url)

        for entry in feed.entries:
            article = {
                "title": entry.title,
                "link": entry.link,
                "summary": entry.summary if "summary" in entry else "",
                "published": entry.published if "published" in entry else "",
            }
            articles.append(article)

    return articles

gathered = fetch_from_rss()
print(len(gathered))
# print(gathered[0])

def fetch_from_url(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            return "Failed to fetch article"

        soup = BeautifulSoup(response.text, "html.parser")

        # Try different possible content containers
        article_body = (
            soup.find("div", {"class": ["_s30J clearfix", "Normal"]}) or  # Try multiple known classes
            soup.find("div", {"data-articlebody": "1"}) or  # Try data attribute
            soup.find("article") or  # Try generic article tag
            soup.find("div", class_="article-body")  # Try generic article body class
        )

        if not article_body:
            print(f"Debug - URL: {url}")  # Debug print
            return "Content not found"

        paragraphs = [p.get_text().strip() for p in article_body.find_all("p")]
        if not paragraphs:  # If no paragraphs found, try getting direct text
            paragraphs = [article_body.get_text().strip()]
            
        return "\n".join(filter(None, paragraphs))  # Filter out empty strings

    except Exception as e:
        print(f"Debug - Error for URL {url}: {str(e)}")  # Debug print
        return f"Error: {str(e)}"
    
for article in gathered:
    article["content"] = fetch_from_url(article["link"])

# Insert the articles into MongoDB
try:
    collection.insert_many(gathered)
    print(f"Successfully inserted {len(gathered)} articles into the database")
except Exception as e:
    print(f"Error inserting into database: {str(e)}")






