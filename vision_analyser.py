import os
import logging
from vertexai.preview.generative_models import GenerativeModel, Part
import vertexai
from dotenv import load_dotenv

load_dotenv()

PROJECT_ID = os.getenv("PROJECT_ID")
LOCATION = os.getenv("LOCATION")

class VisionAnalyzer:

    def __init__(self):
        vertexai.init(project=PROJECT_ID, location=LOCATION)

        self.model = GenerativeModel("gemini-2.5-pro")

    def analyze_image(self, uploaded_file):

        try:
            image_bytes = uploaded_file.read()

            image_part = Part.from_data(
                data=image_bytes,
                mime_type="image/png"
            )

            prompt = self._build_prompt()

            response = self.model.generate_content(
                [prompt, image_part],
                generation_config={
                    "temperature": 0.2,
                    "max_output_tokens": 2048
                }
            )

            return response.text

        except Exception as e:
            logging.error(f"Vision Error: {e}")
            raise

    def _build_prompt(self):
        return """
You are a senior business analyst.

Analyze the Qlik dashboard screenshot deeply.

Do NOT just describe visuals.

Understand:
- KPIs
- Charts
- Tables
- Filters
- Trends
- Relationships

Then explain:

1. Executive Summary
2. KPI Analysis (positive & negative indicators)
3. Trend Analysis
4. Business Insights (hidden insights)
5. Risks and Opportunities
6. Recommendations (actionable)

Use simple business language.
"""