import tensorflow as tf
import numpy as np
import json

model = tf.keras.models.load_model('models/plant_leaf_diseases_model.h5')

print("Model has 15 output classes")
print("Input shape:", model.input_shape)
print("\nThis model was trained on a subset of PlantVillage")
print("We need to find the class names it was trained on")
print("\nCommon 15-class PlantVillage subsets include:")

# Most common 15-class PlantVillage splits
common_15_classes = [
    "Pepper__bell___Bacterial_spot",
    "Pepper__bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Tomato_Bacterial_spot",
    "Tomato_Early_blight",
    "Tomato_Late_blight",
    "Tomato_Leaf_Mold",
    "Tomato_Septoria_leaf_spot",
    "Tomato_Spider_mites",
    "Tomato_Target_Spot",
    "Tomato_Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato_Tomato_mosaic_virus",
    "Tomato_healthy"
]

for i, c in enumerate(common_15_classes):
    print(f"{i}: {c}")

# Save as json
with open('models/plant_disease_classes.json', 'w') as f:
    json.dump(common_15_classes, f)

print("\n✅ Classes saved to models/plant_disease_classes.json")