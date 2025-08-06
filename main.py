import os
import time
import csv
import cv2
import requests
import RPi.GPIO as GPIO
from datetime import datetime
from ultralytics import YOLO


# Load YOLOv5n model
model = YOLO('yolov5n.pt')

openpass_url = f'http://10.43.195.204:30080/cgi-bin/callms.py?state=user&code=user&ms=i54292openpass&port=54292&path=/&page=index.html'

# GPIO setup
PIR_PIN = 18
GPIO.setmode(GPIO.BCM)
GPIO.setup(PIR_PIN, GPIO.IN)

coordinates = []

with open('coordinates.csv', 'r') as file:
    reader = csv.reader(file)
    lat, lon = next(reader)
    coordinates.append(float(lat))
    coordinates.append(float(lon))


# COCO animal/human class IDs
animal_classes = {
    0: 'person',
    14: 'bird',
    15: 'cat',
    16: 'dog',
    17: 'horse',
    18: 'sheep',
    19: 'cow',
    20: 'elephant',
    21: 'bear',
    22: 'zebra',
    23: 'giraffe'
}

# Create Assets folder if it doesn't exist
os.makedirs("Assets", exist_ok=True)

# Detect function
def detect_animal_in_image(image_path, confidence_threshold=0.5):
    try:
        frame = cv2.imread(image_path)
        if frame is None:
            print(f"[ERROR] Couldn't read image: {image_path}")
            return False, []

        resized = cv2.resize(frame, (640, 480))
        results = model(resized)
        detected_subjects = []

        for result in results:
            boxes = result.boxes
            if boxes is not None:
                class_ids = boxes.cls.cpu().numpy().astype(int)
                confidences = boxes.conf.cpu().numpy()

                for class_id, confidence in zip(class_ids, confidences):
                    if class_id in animal_classes and confidence >= confidence_threshold:
                        detected_subjects.append({
                            'subject': animal_classes[class_id],
                            'confidence': float(confidence)
                        })

        return len(detected_subjects) > 0, detected_subjects
    except Exception as e:
        print(f"[ERROR] Detection failed: {e}")
        return False, []

# Capture using ffmpeg
def capture_image_ffmpeg(output_path):
    command = f"ffmpeg -f video4linux2 -i /dev/video0 -frames:v 1 -q:v 2 {output_path} -y -loglevel quiet"
    result = os.system(command)
    if result != 0:
        print("[ERROR] Failed to capture image with ffmpeg")
        return None
    return output_path

# Main loop
print("System initialized. Waiting for motion...")

processing = False

try:
    while True:
        if GPIO.input(PIR_PIN) and not processing:
            processing = True
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            image_path = f"Assets/capture_{timestamp}.jpg"

            print("⚠️  Motion detected! Capturing image...")
            if capture_image_ffmpeg(image_path):
                detected, subjects = detect_animal_in_image(image_path)

                if detected:
                    print("✅ Detected:")
                    for s in subjects:
                        print(f" - {s['subject']}: {s['confidence']:.2f}")
                    
                    response = requests.post(url)
                    print(f'Status Code: {response.status_code}')
                else:
                    print("❌ No animals or humans detected.")
            else:
                print("[WARN] Skipped detection due to image capture failure.")

            time.sleep(2)  # Cooldown
            processing = False

        time.sleep(0.1)  # Prevent CPU overuse

except KeyboardInterrupt:
    print("\nExiting...")

finally:
    GPIO.cleanup()
