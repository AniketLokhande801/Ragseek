# 2. Text to Image search
        # print("\n2. Text to Image Search:")
        # image_results = searcher.hybrid_search(
        #     text_query="football",
        #     search_type="text2image",
        #     top_k=3
        # )
        
        # # Sort results by score in descending order and get the top result
        # if image_results:
        #     top_result = max(image_results, key=lambda x: x['score'])
        #     print(f"\nMost similar image:")
        #     print(f"Title: {top_result['metadata']['title']}")
        #     print(f"Score: {top_result['score']:.4f}")
            
        #     try:
        #         # Display the image with highest score
        #         display_image(top_result['image_data'],  # Use image_data directly from the result
        #                     title=f"{top_result['metadata']['title']} (Score: {top_result['score']:.4f})")
        #     except Exception as e:
        #         print(f"Error displaying image: {e}")
        
    
        # # 3. Image to Text search
        # print("\n3. Image to Text Search:")
        # try:
        #     # Load custom image from file
        #     print("Loading query image...")
        #     with open("hybrid/query_image/query.jpg", "rb") as f:
        #         query_image = f.read()
        #     print("Query image loaded successfully")
            
        #     # Perform image to text search
        #     print("Performing image to text search...")
        #     text_results = searcher.hybrid_search(
        #         image_query=query_image,
        #         search_type="image2text",
        #         top_k=5  # Increase top_k to get more results
        #     )
            
        #     if not text_results:
        #         print("\nNo results found. This might be because:")
        #         print("1. No similar text content was found")
        #         print("2. The image embedding process failed")
        #         print("3. The text index is empty or not properly created")
        #     else:
        #         # Display results
        #         print(f"\nFound {len(text_results)} relevant text passages for the image:")
        #         for i, r in enumerate(text_results, 1):
        #             print(f"\n{i}. Text: {r['metadata']['text_chunk'][:200]}...")
        #             print(f"Title: {r['metadata']['title']}")
        #             print(f"Score: {r['score']:.4f}")
        #             print(f"Source: {r['metadata'].get('source', 'Unknown')}")
            
        #     # Display the query image
        #     try:
        #         print("\nDisplaying query image...")
        #         image = Image.open(io.BytesIO(query_image))
        #         plt.figure(figsize=(8, 6))
        #         plt.imshow(image)
        #         plt.title("Query Image")
        #         plt.axis('off')
        #         plt.show(block=False)
        #         plt.pause(5)  # Show for 5 seconds
        #         plt.close()
        #     except Exception as e:
        #         print(f"Error displaying query image: {str(e)}")

        # except FileNotFoundError:
        #     print("Please place your query image at hybrid/query_image/query.jpg")
        # except Exception as e:
        #     print(f"Error during image to text search: {str(e)}")
        #     import traceback
        #     print("Full error:")
        #     print(traceback.format_exc())
        
        # print("\nImage to text search completed.")
        
        # # 4. Image to Image search
        # print("\n4. Image to Image Search:")
        # try:
        #     # Load custom image from file
        #     print("Loading query image...")
        #     with open("hybrid/query_image/query.jpg", "rb") as f:
        #         query_image = f.read()
        #     print("Query image loaded successfully")
            
        #     # Perform image to image search
        #     print("Performing image to image search...")
        #     image_results = searcher.hybrid_search(
        #         image_query=query_image,
        #         search_type="image2image",
        #         top_k=3
        #     )
            
        #     # Sort results by score and display images
        #     if not image_results:
        #         print("\nNo similar images found")
        #     else:
        #         print(f"\nFound {len(image_results)} similar images:")
        #         for i, result in enumerate(image_results, 1):
        #             print(f"\n{i}. Title: {result['metadata']['title']}")
        #             print(f"Score: {result['score']:.4f}")
        #             try:
        #                 # Display each similar image
        #                 display_image(result['metadata']['image_data'], 
        #                             title=f"Similar Image {i} (Score: {result['score']:.4f})")
        #             except Exception as e:
        #                 print(f"Error displaying image {i}: {str(e)}")
            
        #     # Display the query image for comparison
        #     try:
        #         print("\nDisplaying query image for comparison...")
        #         image = Image.open(io.BytesIO(query_image))
        #         plt.figure(figsize=(8, 6))
        #         plt.imshow(image)
        #         plt.title("Query Image")
        #         plt.axis('off')
        #         plt.show(block=False)
        #         plt.pause(5)  # Show for 5 seconds
        #         plt.close()
        #     except Exception as e:
        #         print(f"Error displaying query image: {str(e)}")

        # except FileNotFoundError:
        #     print("Please place your query image at hybrid/query_image/query.jpg")
        # except Exception as e:
        #     print(f"Error during image to image search: {str(e)}")
        #     import traceback
        #     print("Full error:")
        #     print(traceback.format_exc())
        
        # print("\nImage to image search completed.")