import os
import base64
import uuid
import traceback
from flask import Flask, request, jsonify
from gradio_client import Client, handle_file

app = Flask(__name__)

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({"status": "active", "service": "Virtual Try-On API"})

@app.route('/tryon', methods=['POST'])
def tryon():
    try:
        data = request.json
        if not data or 'human_image' not in data or 'cloth_image' not in data:
            return jsonify({"status": "error", "message": "Missing required base64 images"}), 400
        
        # Save base64 to temp files
        human_path = f"/tmp/human_{uuid.uuid4().hex}.jpg"
        cloth_path = f"/tmp/cloth_{uuid.uuid4().hex}.jpg"
        
        with open(human_path, "wb") as fh:
            fh.write(base64.b64decode(data['human_image']))
        with open(cloth_path, "wb") as fc:
            fc.write(base64.b64decode(data['cloth_image']))
            
        description = data.get('description', 'beautiful dress')
        
        spaces = [
            "yisol/IDM-VTON",
            "samikshachavan/ai-virtual-tryon",
            "wytwyt02/yisol-IDM-VTON",
            "Nymbo/Virtual-Try-On"
        ]
        
        result_file = None
        last_error = ""
        
        for space in spaces:
            try:
                client = Client(space)
                
                # Attempt 1: Standard IDM-VTON Dictionary format
                try:
                    result = client.predict(
                        dict={"background": handle_file(human_path), "layers": [], "composite": None},
                        garm_img=handle_file(cloth_path),
                        garment_des=description,
                        is_checked=True,
                        is_checked_crop=False,
                        denoise_steps=30,
                        seed=42,
                        api_name="/tryon"
                    )
                except Exception as e1:
                    # Attempt 2: Positional format
                    result = client.predict(
                        {"background": handle_file(human_path), "layers": [], "composite": None},
                        handle_file(cloth_path),
                        description,
                        True,
                        False,
                        30,
                        42,
                        api_name="/tryon"
                    )
                
                if isinstance(result, (tuple, list)):
                    result_file = result[0]
                else:
                    result_file = result
                    
                if result_file and os.path.exists(result_file):
                    break
            except Exception as e:
                last_error += f" {space}: {str(e)} |"
                
        # Clean up input files
        if os.path.exists(human_path): os.remove(human_path)
        if os.path.exists(cloth_path): os.remove(cloth_path)
        
        if result_file and os.path.exists(result_file):
            with open(result_file, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            return jsonify({
                "status": "success",
                "image_base64": encoded_string
            })
        else:
            return jsonify({
                "status": "error", 
                "message": f"Failed to generate try-on. {last_error}"
            }), 500
            
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e),
            "traceback": traceback.format_exc()
        }), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
