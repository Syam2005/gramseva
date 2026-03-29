from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import base64
import os
import json
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

CROP_HEALTH_API_KEY = os.getenv('CROP_HEALTH_API_KEY')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={GEMINI_API_KEY}"
ALL_CROPS = [
    'tomato', 'potato', 'corn', 'wheat', 'rice',
    'apple', 'grape', 'cotton', 'sugarcane', 'soybean',
    'pepper', 'peach', 'strawberry', 'cherry', 'orange',
    'mango', 'banana', 'coconut', 'groundnut', 'onion'
]

print("✅ GramSeva ML Service initialized!")
print(f"Crop Health API: {'✅' if CROP_HEALTH_API_KEY else '❌'}")
print(f"Gemini API: {'✅' if GEMINI_API_KEY else '❌'}")

# ============================================
# HELPER
# ============================================
def parse_treatment(val):
    if isinstance(val, list):
        return ' '.join([str(v) for v in val])
    return val or ''

# ============================================
# DETECT DISEASE USING CROP.HEALTH API
# ============================================
def detect_with_crop_health(image_data, crop_type):
    try:
        print(f"Calling crop.health API for {crop_type}...")
        img_b64 = base64.b64encode(image_data).decode('utf-8')

        response = requests.post(
            'https://crop.kindwise.com/api/v1/identification?details=treatment,description,symptoms,severity',
            headers={
                'Api-Key': CROP_HEALTH_API_KEY,
                'Content-Type': 'application/json'
            },
            json={'images': [img_b64]},
            timeout=30
        )

        print(f"crop.health status: {response.status_code}")
        print(f"crop.health response: {response.text[:500]}")

        if response.status_code == 201:
            data = response.json()
            result = data.get('result', {})

            crop_suggestions = result.get('crop', {}).get('suggestions', [])
            detected_crop = crop_suggestions[0].get('name', crop_type) if crop_suggestions else crop_type
            crop_match = crop_type.lower() in detected_crop.lower() or detected_crop.lower() in crop_type.lower()

            disease_suggestions = result.get('disease', {}).get('suggestions', [])

            if disease_suggestions:
                top_disease = disease_suggestions[0]
                disease_name = top_disease.get('name', 'Unknown')
                disease_confidence = top_disease.get('probability', 0)
                is_healthy = 'healthy' in disease_name.lower()

                details = top_disease.get('details', {})
                treatment_data = details.get('treatment', {})

                return {
                    'success': True,
                    'detected_crop': detected_crop,
                    'crop_match': crop_match,
                    'selected_crop': crop_type,
                    'disease': disease_name,
                    'confidence': round(disease_confidence * 100, 1),
                    'is_healthy': is_healthy,
                    'treatment': {
                        'biological': parse_treatment(treatment_data.get('biological')) if treatment_data else '',
                        'chemical': parse_treatment(treatment_data.get('chemical')) if treatment_data else '',
                        'prevention': parse_treatment(treatment_data.get('prevention')) if treatment_data else ''
                    },
                    'description': details.get('description', ''),
                    'symptoms': details.get('symptoms', ''),
                    'source': 'crop_health_api'
                }
            else:
                print("No disease suggestions found")
        else:
            print(f"crop.health error: {response.text}")

    except Exception as e:
        print(f"crop.health exception: {e}")
        import traceback
        traceback.print_exc()

    return None

# ============================================
# GET GEMINI EXPLANATION
# ============================================
def get_gemini_explanation(disease_name, crop_type, is_healthy, crop_match, detected_crop):
    try:
        print("Calling Gemini API for treatment...")

        if not crop_match:
            prompt = f'Agricultural expert. English only. Farmer uploaded {detected_crop} but selected {crop_type}. Return ONLY this exact JSON: {{"actual_crop":"{detected_crop}","wrong_crop_selected":true,"message_to_farmer":"You selected {crop_type} but image shows {detected_crop}.","disease":"Unknown","is_healthy":false,"severity":"Mild","organic_treatment":"Neem oil spray every 7 days","chemical_treatment":"Consult local agronomist","prevention":"Monitor crop regularly","confidence":80}}'
        elif is_healthy:
            prompt = f'Agricultural expert. English only. {crop_type} is healthy. Return ONLY this exact JSON: {{"actual_crop":"{crop_type}","wrong_crop_selected":false,"message_to_farmer":"Your {crop_type} looks healthy!","disease":"Healthy","is_healthy":true,"severity":"Healthy","organic_treatment":"Apply compost regularly","chemical_treatment":"No treatment needed","prevention":"Maintain proper irrigation","confidence":92}}'
        else:
            prompt = f'You are an agricultural expert for Indian farmers. English only. {crop_type} crop has {disease_name}. Return ONLY valid complete JSON no other text: {{"actual_crop":"{crop_type}","wrong_crop_selected":false,"message_to_farmer":"Your {crop_type} has {disease_name}. Treatment needed.","disease":"{disease_name}","is_healthy":false,"severity":"Moderate","organic_treatment":"FILL specific organic treatment for {disease_name}","chemical_treatment":"FILL specific Indian chemical with dosage for {disease_name}","prevention":"FILL specific prevention for {disease_name}","confidence":88}}'

        response = requests.post(
            GEMINI_URL,
            headers={'Content-Type': 'application/json'},
            json={
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "temperature": 0.1,
                    "maxOutputTokens": 400
                }
            },
            timeout=30
        )

        print(f"Gemini status: {response.status_code}")

        if response.status_code == 429:
            print("Gemini quota exceeded")
            return None

        if response.status_code != 200:
            print(f"Gemini error: {response.text[:200]}")
            return None

        full_response = response.json()
        print(f"Full Gemini response: {json.dumps(full_response, indent=2)[:1000]}")
        text = full_response['candidates'][0]['content']['parts'][0]['text'].strip()
        print(f"Gemini text length: {len(text)}")
        print(f"Gemini full text: {text}")

        if '```json' in text:
            text = text.split('```json')[1].split('```')[0].strip()
        elif '```' in text:
            text = text.split('```')[1].split('```')[0].strip()

        try:
            gemini_data = json.loads(text)
            print(f"Gemini parsed successfully!")
            return gemini_data
        except json.JSONDecodeError:
            print(f"JSON parse failed: {text[:200]}")
            return None

    except Exception as e:
        print(f"Gemini error: {e}")
        return None
# ============================================
# COMBINE RESULTS
# ============================================
def combine_results(crop_health_result, gemini_result, crop_type):
    if gemini_result and gemini_result.get('wrong_crop_selected'):
        return {
            'success': True,
            'wrong_crop': True,
            'selected_crop': crop_type,
            'actual_crop': gemini_result.get('actual_crop', 'Unknown'),
            'message': gemini_result.get('message_to_farmer', 'Wrong crop selected'),
            'disease': gemini_result.get('disease', 'Unknown'),
            'severity': gemini_result.get('severity', 'Unknown'),
            'confidence': gemini_result.get('confidence', 0),
            'is_healthy': gemini_result.get('is_healthy', False),
            'treatment': {
                'organic': gemini_result.get('organic_treatment', ''),
                'chemical': gemini_result.get('chemical_treatment', ''),
                'prevention': gemini_result.get('prevention', '')
            },
            'source': 'gemini_vision'
        }

    disease = ''
    confidence = 0
    is_healthy = False
    severity = 'Mild'
    treatment = {}
    message = ''

    if crop_health_result:
        disease = crop_health_result.get('disease', '')
        confidence = crop_health_result.get('confidence', 0)
        is_healthy = crop_health_result.get('is_healthy', False)
        treatment = {
            'organic': crop_health_result['treatment'].get('biological', ''),
            'chemical': crop_health_result['treatment'].get('chemical', ''),
            'prevention': crop_health_result['treatment'].get('prevention', '')
        }

    if gemini_result:
        if not disease:
            disease = gemini_result.get('disease', 'Unknown')
        is_healthy = gemini_result.get('is_healthy', is_healthy)
        severity = gemini_result.get('severity', 'Mild')
        message = gemini_result.get('message_to_farmer', '')

        gemini_treatment = {
            'organic': gemini_result.get('organic_treatment', ''),
            'chemical': gemini_result.get('chemical_treatment', ''),
            'prevention': gemini_result.get('prevention', '')
        }

        treatment = {
            'organic': treatment.get('organic') or gemini_treatment['organic'],
            'chemical': treatment.get('chemical') or gemini_treatment['chemical'],
            'prevention': treatment.get('prevention') or gemini_treatment['prevention']
        }

        if not confidence:
            confidence = gemini_result.get('confidence', 75)

    if is_healthy:
        severity = 'Healthy'
    elif not severity or severity == 'Unknown':
        severity = 'Severe' if confidence > 85 else 'Moderate' if confidence > 65 else 'Mild'

    return {
        'success': True,
        'wrong_crop': False,
        'selected_crop': crop_type,
        'actual_crop': crop_type,
        'message': message,
        'disease': disease or 'Unknown',
        'severity': severity,
        'confidence': confidence,
        'is_healthy': is_healthy,
        'treatment': treatment,
        'source': 'crop_health_api + gemini'
    }

# ============================================
# ROUTES
# ============================================
@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'message': 'GramSeva ML Service 🌿',
        'crop_health_api': bool(CROP_HEALTH_API_KEY),
        'gemini_api': bool(GEMINI_API_KEY),
        'supported_crops': ALL_CROPS
    })

@app.route('/predict', methods=['POST'])
def predict():
    try:
        print("\n🚀 REQUEST STARTED")

        data = request.get_json(force=True)
        image_url = data.get('image_url')
        crop_type = data.get('crop_type', 'tomato').lower()

        if not image_url:
            return jsonify({'error': 'No image URL provided'}), 400

        print("Step 1: Downloading image...")

        # ⬇️ IMAGE DOWNLOAD
        try:
            img_response = requests.get(
                image_url,
                timeout=20,
                headers={'User-Agent': 'Mozilla/5.0'},
                verify=False
            )
            if img_response.status_code != 200:
                print("❌ Image download failed")
                return jsonify({'error': 'Could not download image'}), 400

            image_data = img_response.content
            print(f"✅ Image downloaded: {len(image_data)} bytes")

        except Exception as e:
            print("❌ Download error:", str(e))
            return jsonify({'error': f'Download error: {str(e)}'}), 400

        print("Step 2: Calling crop health...")

        # ⬇️ CROP HEALTH
        crop_health_result = detect_with_crop_health(image_data, crop_type)

        print("Crop health result:", crop_health_result is not None)

        print("Step 3: Calling Gemini...")

        # ⬇️ GEMINI
        disease_name = crop_health_result.get('disease', 'Unknown') if crop_health_result else 'Unknown'
        is_healthy = crop_health_result.get('is_healthy', False) if crop_health_result else False
        crop_match = crop_health_result.get('crop_match', True) if crop_health_result else True
        detected_crop = crop_health_result.get('detected_crop', crop_type) if crop_health_result else crop_type

        gemini_result = get_gemini_explanation(
            disease_name, crop_type,
            is_healthy, crop_match, detected_crop
        )

        print("Gemini result:", gemini_result is not None)

        print("Step 4: Combining results...")

        final_result = combine_results(crop_health_result, gemini_result, crop_type)

        print("✅ FINAL RESULT READY")

        return jsonify(final_result)

    except Exception as e:
        print("❌ FULL ERROR:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🌿 Starting GramSeva ML Service on port 5001...")
    app.run(host='0.0.0.0', port=5001, debug=True)