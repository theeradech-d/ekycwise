
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.components import containers
import cv2
import numpy as np
import os
import urllib.request

class InteractiveObjectSegmentor:
    def __init__(self, model_name='magic_touch.tflite'):
        self.segmenter = None
        # Use current working directory for model path (Supports Docker/Binary)
        self.model_path = os.path.join(os.getcwd(), model_name)
        self.download_model()
        self.init_segmenter()

    def download_model(self):
        if not os.path.exists(self.model_path):
            print(f"Downloading Interactive Segmenter model to {self.model_path}...")
            url = "https://storage.googleapis.com/mediapipe-models/interactive_segmenter/magic_touch/float32/1/magic_touch.tflite"
            try:
                urllib.request.urlretrieve(url, self.model_path)
                print("Model downloaded successfully.")
            except Exception as e:
                print(f"Error downloading model: {e}")

    def init_segmenter(self):
        if not os.path.exists(self.model_path):
            print("Model not found. Cannot initialize segmenter.")
            return

        base_options = python.BaseOptions(model_asset_path=self.model_path)
        
        # InteractiveSegmenter (v0.10.x) does not use 'running_mode' (always IMAGE)
        options = vision.InteractiveSegmenterOptions(
            base_options=base_options,
            output_category_mask=True,
            output_confidence_masks=False)
        
        try:
            self.segmenter = vision.InteractiveSegmenter.create_from_options(options)
            print("[-] MediaPipe Interactive Segmenter initialized.")
        except Exception as e:
            print(f"Error initializing Interactive Segmenter: {e}")

    def segment_center(self, image):
        """
        Segments the object located at the center of the image.
        """
        return self.segment_point(image, 0.5, 0.5)

    def segment_point(self, image, x, y):
        """
        Segments the object at the normalized coordinates (x, y).
        x, y: float [0, 1]
        """
        if self.segmenter is None:
            return None, None

        # Format validation
        if x < 0 or x > 1 or y < 0 or y > 1:
            print(f"Error: Coordinates ({x}, {y}) out of normalized range [0, 1]")
            return None, None

        rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)

        # Create Region of Interest (ROI) at the specified point
        roi = vision.InteractiveSegmenterRegionOfInterest(
            format=vision.InteractiveSegmenterRegionOfInterest.Format.KEYPOINT,
            keypoint=containers.keypoint.NormalizedKeypoint(x, y))

        # Perform segmentation
        result = self.segmenter.segment(mp_image, roi)
        
        # Extract category mask
        category_mask = result.category_mask
        
        if category_mask:
            return result, category_mask.numpy_view()
        
        return result, None

    def draw_mask_on_image(self, original_image, category_mask, point=None, color=(0, 255, 0), alpha=0.5):
        """
        Overlays the segmentation mask on the original image.
        point: tuple (x, y) normalized coordinates to draw as a red dot.
        """
        if category_mask is None:
            output_image = original_image.copy()
            area_percent = 0.0
        else:
            # Mask Preprocessing
            mask = category_mask.astype(np.uint8)
            if mask.shape[:2] != original_image.shape[:2]:
                mask = cv2.resize(mask, (original_image.shape[1], original_image.shape[0]), interpolation=cv2.INTER_NEAREST)

            output_image = original_image.copy()
            
            # --- Logic for Selected Object vs Background ---
            selected_mask = np.zeros_like(mask)
            background_mask = np.ones_like(mask) # Start with all 'True' (1)
            
            # Find the selected object contour
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            c_selected = None
            
            h, w = output_image.shape[:2]

            if contours:
                if point:
                    px, py = int(point[0] * w), int(point[1] * h)
                    for contour in contours:
                        if cv2.pointPolygonTest(contour, (px, py), False) >= 0:
                            c_selected = contour
                            break
                
                # Fallback if no specific object selected by point, use largest
                if c_selected is None:
                    c_selected = max(contours, key=cv2.contourArea)

            # 1. Create Mask for Selected Object (Green)
            if c_selected is not None:
                cv2.drawContours(selected_mask, [c_selected], -1, 1, thickness=cv2.FILLED)
                
            # 2. Create Mask for "Everything Else" (Red)
            # Logic: (Original Mask OR Inverse Mask) - Selected Mask? 
            # Request: "object other than detected is red". 
            # If the model returns multiple objects in 'category_mask', 
            # usually category_mask has values 1, 2, 3... or just 1 for object, 0 for bg.
            # Interactive Segmenter usually return binary: 1 = INTEREST, 0 = BACKGROUND.
            # If input wants "Everything else" as red, it means BACKGROUND is red.
            # So: Selected Object = Green. Background = Red.
            
            background_mask = 1 - selected_mask
            
            # Color Overlays
            # Green Overlay (Selected)
            green_overlay = np.zeros_like(original_image)
            green_overlay[:] = (0, 255, 0) # Green
            
            # Red Overlay (Background/Other)
            red_overlay = np.zeros_like(original_image)
            red_overlay[:] = (0, 0, 255) # Red

            # Apply Blending
            # Where selected (1), blend Green.
            mask_indices_green = selected_mask > 0
            output_image[mask_indices_green] = cv2.addWeighted(original_image[mask_indices_green], 1 - alpha, green_overlay[mask_indices_green], alpha, 0)
            
            # Where background (1), blend Red.
            mask_indices_red = background_mask > 0
            output_image[mask_indices_red] = cv2.addWeighted(original_image[mask_indices_red], 1 - alpha, red_overlay[mask_indices_red], alpha, 0)

            # --- Metrics & Box for Selected (Positive) ---
            object_area_pixels = np.sum(selected_mask > 0)
            total_pixels = h * w
            area_percent = (object_area_pixels / total_pixels) * 100
            
            if c_selected is not None:
                x_rect, y_rect, w_rect, h_rect = cv2.boundingRect(c_selected)
                
                # Draw Green Bounding Box
                cv2.rectangle(output_image, (x_rect, y_rect), (x_rect + w_rect, y_rect + h_rect), (0, 255, 0), 2)
                
                # Draw Text (Area %)
                text = f"Area: {area_percent:.2f}%"
                text_y = y_rect - 10 if y_rect - 10 > 10 else y_rect + 20
                cv2.putText(output_image, text, (x_rect, text_y), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            # --- Metrics & Box for Negative (Background) ---
            bg_area_pixels = np.sum(background_mask > 0)
            bg_percent = (bg_area_pixels / total_pixels) * 100
            
            # Find largest background contour for box
            bg_contours, _ = cv2.findContours(background_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if bg_contours:
                c_bg = max(bg_contours, key=cv2.contourArea)
                bx, by, bw, bh = cv2.boundingRect(c_bg)
                
                # Draw Red Bounding Box
                cv2.rectangle(output_image, (bx, by), (bx + bw, by + bh), (0, 0, 255), 2)
                
                # Draw Red Text
                # Position text slightly offset to ensure visibility if overlapping with green
                bg_text = f"Negative: {bg_percent:.2f}%"
                # Put near top-left of the box, but shift down a bit if it's 0,0
                text_y_bg = by + 30 if by < 20 else by - 10
                cv2.putText(output_image, bg_text, (bx + 10, text_y_bg), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
        
        # Draw the point if provided
        if point:
             # Calculate pixel coordinates
             h, w = output_image.shape[:2]
             px, py = int(point[0] * w), int(point[1] * h)
             # Draw Red Dot
             cv2.circle(output_image, (px, py), 10, (0, 0, 255), -1) 
             # Draw White Border
             cv2.circle(output_image, (px, py), 12, (255, 255, 255), 2)
             
        return output_image, area_percent

    def analyze_segmentation(self, image):
        """
        Analyzes the image for segmentation at the center point (0.5, 0.5)
        and returns structured statistics.
        """
        result, category_mask = self.segment_point(image, 0.5, 0.5)
        
        h, w = image.shape[:2]
        
        stats = {
            "image": {"w": w, "h": h},
            "positive_zone": 0.0,
            "negative_zone": 0.0,
            "positive_box": {"x": 0, "y": 0, "w": 0, "h": 0},
            "negative_box": {"x": 0, "y": 0, "w": 0, "h": 0}
        }

        if category_mask is None:
            return stats
            
        # Ensure mask is uint8 and correct size
        mask = category_mask.astype(np.uint8)
        if mask.shape[:2] != image.shape[:2]:
            mask = cv2.resize(mask, (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST)

        total_pixels = h * w
        if total_pixels == 0: return stats

        # FindContours logic to identify the selected object (similar to draw_mask_on_image)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        c_selected = None
        
        if contours:
            # We used center point 0.5, 0.5
            px, py = int(0.5 * w), int(0.5 * h)
            for contour in contours:
                if cv2.pointPolygonTest(contour, (px, py), False) >= 0:
                    c_selected = contour
                    break
            
            if c_selected is None:
                c_selected = max(contours, key=cv2.contourArea)

        selected_mask = np.zeros_like(mask)
        if c_selected is not None:
             cv2.drawContours(selected_mask, [c_selected], -1, 1, thickness=cv2.FILLED)
        
        background_mask = 1 - selected_mask

        # Calculate Statistics
        # Positive Zone
        pos_area = np.sum(selected_mask > 0)
        stats["positive_zone"] = (pos_area / total_pixels)
        
        if c_selected is not None:
            x, y, w_rect, h_rect = cv2.boundingRect(c_selected)
            stats["positive_box"] = {"x": x, "y": y, "w": w_rect, "h": h_rect}

        # Negative Zone
        neg_area = np.sum(background_mask > 0)
        stats["negative_zone"] = (neg_area / total_pixels)
        
        bg_contours, _ = cv2.findContours(background_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if bg_contours:
            c_bg = max(bg_contours, key=cv2.contourArea)
            bx, by, bw, bh = cv2.boundingRect(c_bg)
            stats["negative_box"] = {"x": bx, "y": by, "w": bw, "h": bh}
            
        return stats

if __name__ == "__main__":
    # Test block
    segmentor = InteractiveObjectSegmentor()
    
    # Try with a sample image if exists, or just print usage
    # Assuming 'test.png' or similar might exist based on file listing ('test.png', 'test2.png')
    test_img_path = '2585__passport__019a5248-40a4-7ddc-bad7-3b6bce5ff8f3-1762317058212-9a16.jpg'
    if os.path.exists(test_img_path):
        img = cv2.imread(test_img_path)
        if img is not None:
            result, mask = segmentor.segment_center(img)
            if mask is not None:
                print("Segmentation successful.")
                output, percent = segmentor.draw_mask_on_image(img, mask, point=(0.5, 0.5))
                print(f"Object area percent: {percent:.2f}%")
                
                # Test Analysis
                stats = segmentor.analyze_segmentation(img)
                print("Stats:", stats)
                
                cv2.imwrite('test_segmentation_output.jpg', output)
            else:
                print("Segmentation failed or no mask returned.")
    else:
        print(f"Test image {test_img_path} not found.")
