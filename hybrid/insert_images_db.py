import os
import pymongo
import gridfs

# Connect to MongoDB
client = pymongo.MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
db = client["rss_data"]

# Create a GridFS instance
fs = gridfs.GridFS(db, collection="image_coll")

# Folder containing images
folder_path = "hybrid/images_to_insert"

# Loop through all image files
for filename in os.listdir(folder_path):
    file_path = os.path.join(folder_path, filename)

    # Ensure it's a file and an image
    if os.path.isfile(file_path) and filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
        with open(file_path, "rb") as image_file:
            file_id = fs.put(image_file, filename=filename, contentType="image/" + filename.split('.')[-1])
            print(f"Inserted {filename} with ID {file_id}")

print("All images inserted successfully in GridFS!")
