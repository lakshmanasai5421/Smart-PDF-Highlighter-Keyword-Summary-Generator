# app.py
import fitz  # PyMuPDF
import os
import re
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "outputs"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)


@app.route('/')
def index():
    return render_template("index.html")


@app.route('/process', methods=['POST'])
def process_pdf():
    if 'pdf' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400
    
    file = request.files['pdf']
    if file.filename == '':
        return jsonify({"error": "Empty filename"}), 400

    keywords = request.form.get("keywords", "")
    if not keywords:
        return jsonify({"error": "No keywords provided"}), 400

    base_keywords = [kw.strip().lower() for kw in keywords.split(",") if kw.strip()]
    term_to_base = {kw: kw for kw in base_keywords}
    
    filename = secure_filename(file.filename)
    input_pdf_path = os.path.join(UPLOAD_FOLDER, filename)
    output_pdf_path = os.path.join(OUTPUT_FOLDER, f"highlighted_{filename}")
    file.save(input_pdf_path)

    # === PDF Processing ===
    doc = fitz.open(input_pdf_path)
    hits = []  # (page_number, keyword)

    for page_num, page in enumerate(doc):
        text = page.get_text().lower()

        for term in term_to_base:
            if re.search(r'\b' + re.escape(term) + r'\b', text):
                # Highlight each occurrence
                for inst in page.search_for(term):
                    highlight = page.add_highlight_annot(inst)
                    highlight.set_colors(stroke=(1, 1, 0))  # Yellow
                    highlight.update()
                hits.append((page_num + 1, term))

    # === Add summary page at the end ===
    if hits:
        summary_page = doc.new_page(-1)
        y = 50
        summary_page.insert_text((50, y), "📝 Keywords Found (Page Number)", fontsize=16, fill=(0, 0, 1))
        y += 30

        for page_number, term in hits:
            text_line = f"[Pg {page_number}] {term}"
            if y > 750:  # create new page if needed
                summary_page = doc.new_page(-1)
                y = 50
                summary_page.insert_text((50, y), "📝 Continued Keywords", fontsize=16, fill=(0, 0, 1))
                y += 30
            summary_page.insert_text((60, y), text_line, fontsize=11, fill=(0, 0, 0))
            y += 15

    # Save PDF
    doc.save(output_pdf_path, garbage=4, deflate=True)
    doc.close()

    return send_file(output_pdf_path, as_attachment=True)


if __name__ == '__main__':
    app.run(debug=True)
