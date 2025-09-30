import sys
from PIL import Image, ImageChops
import numpy as np

def compare_images(image_path1, image_path2):
    """
    Compares two images and returns the Mean Squared Error (MSE).
    MSE of 0.0 means the images are identical.
    Requires Pillow and numpy libraries.
    """
    try:
        # Open images
        img1 = Image.open(image_path1).convert("RGB")
        img2 = Image.open(image_path2).convert("RGB")

        # Check if dimensions are the same
        if img1.size != img2.size:
            print(f"Error: Image dimensions do not match.")
            print(f"  - {image_path1}: {img1.size}")
            print(f"  - {image_path2}: {img2.size}")
            return None

        # Calculate the difference
        diff = ImageChops.difference(img1, img2)
        
        # The diff image is all black if images are identical
        if not diff.getbbox():
            return 0.0

        # Otherwise, calculate the MSE
        diff_array = np.array(diff)
        mse = np.mean(diff_array**2)
        return mse

    except FileNotFoundError as e:
        print(f"Error: {e}. Please check the file paths.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return None

if __name__ == "__main__":
    # Check for required libraries and provide installation instructions
    try:
        import PIL
        import numpy
    except ImportError:
        print("Error: Missing required libraries.")
        print("Please install them by running: pip install Pillow numpy")
        sys.exit(1)

    # Check for correct number of command-line arguments
    if len(sys.argv) != 3:
        print("Usage: python image_diff_check.py <generated_image_path> <reference_image_path>")
        sys.exit(1)

    generated_image = sys.argv[1]
    reference_image = sys.argv[2]

    print(f"Comparing '{generated_image}' with '{reference_image}'...")
    
    mse_value = compare_images(generated_image, reference_image)

    if mse_value is not None:
        if mse_value == 0.0:
            print("✅ Test Passed: Images are identical.")
            sys.exit(0) # Exit with success code
        else:
            print(f"❌ Test Failed: Images are different.")
            print(f"   Mean Squared Error: {mse_value}")
            sys.exit(1) # Exit with failure code
