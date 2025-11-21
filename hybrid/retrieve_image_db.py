import pymongo
import gridfs
from PIL import Image
import io
import matplotlib.pyplot as plt

class ImageRetriever:
    def __init__(self):
        # Connect to MongoDB
        self.client = pymongo.MongoClient("mongodb+srv://atharvaschaudhari07:ragreactfastapi07@ragfastapi.oblzj.mongodb.net/")
        self.db = self.client["rss_data"]
        self.fs = gridfs.GridFS(self.db, collection="image_coll")

    def get_image_by_id(self, file_id):
        """Retrieve a single image by its ID"""
        try:
            # Get image from GridFS
            grid_out = self.fs.get(file_id)
            image_data = grid_out.read()
            
            # Convert to PIL Image
            image = Image.open(io.BytesIO(image_data))
            return {
                'image': image,
                'filename': grid_out.filename,
                'metadata': grid_out.metadata,
                'content_type': grid_out.content_type
            }
        except Exception as e:
            print(f"Error retrieving image with ID {file_id}: {e}")
            return None

    def get_all_images(self):
        """Retrieve all images from GridFS"""
        images = []
        for grid_out in self.fs.find():
            try:
                image_data = grid_out.read()
                image = Image.open(io.BytesIO(image_data))
                images.append({
                    'id': grid_out._id,
                    'image': image,
                    'filename': grid_out.filename,
                    'metadata': grid_out.metadata,
                    'content_type': grid_out.content_type
                })
            except Exception as e:
                print(f"Error retrieving image {grid_out.filename}: {e}")
                continue
        return images

    def display_image(self, image_data):
        """Display a single image using matplotlib"""
        plt.figure(figsize=(10, 8))
        plt.imshow(image_data['image'])
        plt.title(f"Image: {image_data['filename']}")
        plt.axis('off')
        plt.show()

    def display_all_images(self, images, cols=3):
        """Display multiple images in a grid"""
        n_images = len(images)
        rows = (n_images + cols - 1) // cols
        
        plt.figure(figsize=(15, 5*rows))
        for i, img_data in enumerate(images):
            plt.subplot(rows, cols, i + 1)
            plt.imshow(img_data['image'])
            plt.title(f"Image: {img_data['filename']}")
            plt.axis('off')
        plt.tight_layout()
        plt.show()

    def save_image(self, image_data, save_path):
        """Save an image to disk"""
        try:
            image_data['image'].save(save_path)
            print(f"Image saved successfully to {save_path}")
        except Exception as e:
            print(f"Error saving image: {e}")

# Example usage
if __name__ == "__main__":
    # Initialize the retriever
    retriever = ImageRetriever()

    # 1. Get and display a single image by ID
    # file_id = "your_file_id_here"  # Replace with actual file ID
    # image_data = retriever.get_image_by_id(file_id)
    # if image_data:
    #     print(f"Retrieved image: {image_data['filename']}")
    #     retriever.display_image(image_data)
        
    #     # Save the image if needed
    #     retriever.save_image(image_data, f"downloaded_{image_data['filename']}")

    # 2. Get and display all images
    print("\nRetrieving all images...")
    all_images = retriever.get_all_images()
    print(f"Found {len(all_images)} images")
    
    if all_images:
        # Display all images in a grid
        retriever.display_all_images(all_images)
        
        # Print information about each image
        for img in all_images:
            print(f"\nFilename: {img['filename']}")
            print(f"ID: {img['id']}")
            print(f"Content Type: {img['content_type']}")
            print(f"Metadata: {img['metadata']}")
