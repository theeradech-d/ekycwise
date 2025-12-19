import cv2
import numpy as np
import argparse
import os

def detect_glare_cv2(img, v_thresh=230, s_thresh=50):
    """
    Detects glare in an OpenCV image object (numpy array).
    
    Args:
        img (numpy array): Input image in BGR format.
        v_thresh (int): Minimum Value (brightness) threshold (0-255).
        s_thresh (int): Maximum Saturation threshold (0-255).
        
    Returns:
        tuple: (glare_ratio, result_image, mask)
    """
    if img is None:
        return 0.0, None, None

    # Convert to HSV
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    
    # Create mask: (s < s_thresh) AND (v > v_thresh)
    lower_hsv = np.array([0, 0, v_thresh])
    upper_hsv = np.array([180, s_thresh, 255])
    
    glare_mask = cv2.inRange(hsv, lower_hsv, upper_hsv)

    # Clean up mask
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    glare_mask = cv2.morphologyEx(glare_mask, cv2.MORPH_OPEN, kernel)
    glare_mask = cv2.dilate(glare_mask, kernel, iterations=1)

    # Calculate Ratio
    total_pixels = img.shape[0] * img.shape[1]
    glare_pixels = cv2.countNonZero(glare_mask)
    glare_ratio = (glare_pixels / total_pixels) * 100

    # Visualize
    result = img.copy()
    contours, _ = cv2.findContours(glare_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(result, contours, -1, (0, 255, 0), 2)
    
    glare_boxes = []
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        glare_boxes.append({"x": x, "y": y, "w": w, "h": h})
    
    # Highlight glare areas
    # Create a semi-transparent overlay
    overlay = result.copy()
    overlay[glare_mask == 255] = [0, 255, 0]
    cv2.addWeighted(overlay, 0.3, result, 0.7, 0, result)

    return glare_ratio, result, glare_mask, glare_boxes

def detect_glare(image_path, output_path='glare_result.jpg', show_output=True):
    """
    Detects glare in an image file.
    """
    # 1. Load Image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not read image at {image_path}")
        return 0.0

    # 2. Call the core function
    glare_ratio, result, _, _ = detect_glare_cv2(img)

    print(f"[-] Analyzed: {os.path.basename(image_path)}")
    print(f"[-] Glare Area: {glare_ratio:.2f}%")

    # 3. Save
    if output_path:
        cv2.imwrite(output_path, result)
        print(f"[-] Result saved to: {output_path}")

    # Determining a "Good" or "Bad" result based on heuristic
    if glare_ratio > 3.0:
        print("[!] Warning: High glare detected! Image might be unreadable.")
    else:
        print("[+] Glare levels appear acceptable.")

    return glare_ratio

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Detect glare/specular reflection in ID cards or Passports.")
    parser.add_argument("--input", "-i", type=str, help="Path to input image")
    parser.add_argument("--output", "-o", type=str, default="glare_result.jpg", help="Path to save output image")
    
    args = parser.parse_args()

    # If no input provided, try to find a jpg in the current dir for demonstration
    input_file = args.input
    if not input_file:
        # Just pick the first jpg found in current directory for demo
        import glob
        jpgs = glob.glob("*.jpg")
        if jpgs:
            input_file = jpgs[0]
            print(f"No input specified, using: {input_file}")
        else:
            print("Please specify an input image using --input <path>")
            exit(1)

    detect_glare(input_file, args.output)
