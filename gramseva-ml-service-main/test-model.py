import tensorflow as tf
import numpy as np
from PIL import Image
import json
import io
import os

# Load model
print("Loading model...")
model = tf.keras.models.load_model('models/trained_model.h5', compile=False)
with open('models/plant_disease_classes.json') as f:
    classes = json.load(f)
print(f"✅ Model loaded! Classes: {len(classes)}")
print(f"Input shape: {model.input_shape}")
print(f"\nAll 38 classes:")
for i, c in enumerate(classes):
    print(f"  {i}: {c}")

# Create a simple test image (green leaf simulation)
print("\n--- Testing with synthetic images ---")

def test_with_color(r, g, b, label):
    # Create solid color image
    img = Image.new('RGB', (128, 128), (r, g, b))
    img_array = np.array(img) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    
    predictions = model.predict(img_array, verbose=0)
    all_preds = sorted(
        [(float(predictions[0][i]), classes[i]) for i in range(len(classes))],
        reverse=True
    )
    
    print(f"\n{label} (RGB: {r},{g},{b}):")
    print(f"Top 3 predictions:")
    for s, c in all_preds[:3]:
        print(f"  {c}: {round(s*100, 4)}%")

# Test with different colors
test_with_color(34, 139, 34, "Healthy green leaf")
test_with_color(139, 69, 19, "Brown diseased leaf")
test_with_color(255, 255, 0, "Yellow diseased leaf")
test_with_color(128, 128, 128, "Gray/dry leaf")

print("\n✅ Model test complete!")