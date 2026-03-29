import tensorflow as tf
import json

print("Loading model...")
model = tf.keras.models.load_model('models/plant_leaf_diseases_model.h5')

print("\nModel Summary:")
model.summary()

print(f"\nOutput classes: {model.output_shape}")
print(f"Number of classes: {model.output_shape[-1]}")