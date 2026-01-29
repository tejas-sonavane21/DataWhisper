"""
Gemini AI Service - Handles all AI-powered operations
Updated to use the latest google-genai library
"""
from google import genai
import json
import re
from typing import Dict, Any, Optional, Tuple, List


class GeminiService:
    """Service for interacting with Google Gemini API"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.client = None
        self.model_name = 'gemini-2.5-flash'  # Using latest stable model or user preference
        self._configure()
    
    def _configure(self):
        """Configure the Gemini API Client"""
        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                print(f"Error configuring Gemini client: {e}")
                self.client = None
    
    def set_api_key(self, api_key: str):
        """Update API key and reconfigure"""
        self.api_key = api_key
        self._configure()
    
    def _clean_json_response(self, text: str) -> str:
        """Clean JSON response from markdown formatting"""
        if not text:
            return ""
        text = text.strip()
        if text.startswith('```'):
            text = re.sub(r'^```(?:json)?\n?', '', text)
            text = re.sub(r'\n?```$', '', text)
        return text.strip()
    
    def _generate_content(self, prompt: str) -> Optional[str]:
        """Helper to generate content using the properly configured client"""
        if not self.client:
            print("Gemini client not configured")
            return None
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            
            # Try multiple ways to extract text from response
            text = None
            
            # Method 1: Direct .text attribute
            if hasattr(response, 'text') and response.text:
                text = response.text
            
            # Method 2: Check candidates
            elif hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'content') and candidate.content:
                    if hasattr(candidate.content, 'parts') and candidate.content.parts:
                        parts_text = []
                        for part in candidate.content.parts:
                            if hasattr(part, 'text') and part.text:
                                parts_text.append(part.text)
                        text = ''.join(parts_text)
            
            if text:
                return text
            else:
                print(f"Gemini response had no extractable text. Response type: {type(response)}")
                print(f"Response attributes: {dir(response)}")
                return None
                
        except Exception as e:
            print(f"Gemini generation error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def analyze_dataset(self, df_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze dataset and generate comprehensive insights with smart chart recommendations
        """
        if not self.client:
            return {"error": "Gemini API not configured. Please provide an API key."}
        
        prompt = f"""You are an expert data analyst. Analyze this dataset deeply and understand what type of data this is (sales data, employee data, financial data, survey data, etc.).

Dataset Information:
- Shape: {df_info['shape'][0]} rows × {df_info['shape'][1]} columns
- Columns: {', '.join(df_info['columns'])}
- Data Types: {json.dumps(df_info['dtypes'], indent=2)}
- Null Values: {json.dumps(df_info['null_counts'], indent=2)}
- Statistical Summary: {json.dumps(df_info['stats'], indent=2)}
- Sample Data (first 5 rows): {json.dumps(df_info['sample'], indent=2)}
- Categorical Info: {json.dumps(df_info.get('categorical_info', {}), indent=2)}

First, identify what KIND of dataset this is (e.g., "Sales Performance Data", "Employee HR Data", "Customer Survey Data", etc.)

Then provide your analysis in the following JSON format (valid JSON only, no markdown):
{{
    "dataset_type": "Brief description of what this dataset represents",
    "summary": "A 2-3 sentence executive summary explaining what this data is about and its main characteristics",
    "key_insights": [
        "Specific insight about the data patterns",
        "Insight about notable trends or anomalies", 
        "Insight about data distribution",
        "Insight about potential correlations",
        "Actionable recommendation based on the data"
    ],
    "data_quality": {{
        "score": 85,
        "issues": ["Specific data quality issues found"],
        "recommendations": ["Specific cleaning suggestions"]
    }},
    "column_analysis": {{
        "key_metrics": ["Columns that are key performance indicators"],
        "dimensions": ["Columns good for grouping/segmentation"],
        "time_columns": ["Any date/time columns for trends"],
        "numeric_measures": ["Numeric columns for calculations"]
    }},
    "smart_visualizations": [
        {{
            "type": "bar",
            "title": "Descriptive chart title explaining the insight",
            "x_column": "exact_column_name",
            "y_column": "exact_column_name_or_null",
            "aggregation": "sum/mean/count/none",
            "reason": "Why this chart reveals important insights",
            "priority": 1
        }},
        {{
            "type": "pie",
            "title": "Distribution chart title",
            "x_column": "categorical_column",
            "y_column": null,
            "aggregation": "count",
            "reason": "Shows composition/distribution",
            "priority": 2
        }},
        {{
            "type": "line",
            "title": "Trend chart title",
            "x_column": "time_or_sequence_column",
            "y_column": "metric_column",
            "aggregation": "sum/mean",
            "reason": "Shows trends over time/sequence",
            "priority": 3
        }},
        {{
            "type": "scatter",
            "title": "Correlation chart title",
            "x_column": "numeric_column_1",
            "y_column": "numeric_column_2",
            "aggregation": "none",
            "reason": "Shows relationship between variables",
            "priority": 4
        }}
    ],
    "business_insights": [
        "Key business finding from the data",
        "Actionable recommendation",
        "Potential area of concern or opportunity"
    ],
    "suggested_questions": [
        "What questions would be valuable to ask about this data?"
    ]
}}

IMPORTANT RULES:
1. Only suggest charts that make sense for THIS specific dataset
2. Use EXACT column names from the dataset
3. Prioritize charts that reveal the most important insights
4. For sales/revenue data: focus on performance metrics, regional breakdowns, trends
5. For employee/HR data: focus on department distribution, salary analysis, tenure
6. For customer data: focus on segmentation, behavior patterns
7. Return ONLY valid JSON, no additional text or markdown formatting."""

        try:
            response_text = self._generate_content(prompt)
            if not response_text:
                raise Exception("Empty response from AI")
                
            clean_text = self._clean_json_response(response_text)
            return json.loads(clean_text)
        except json.JSONDecodeError as e:
            return {
                "dataset_type": "Data Analysis",
                "summary": "Dataset loaded successfully for analysis.",
                "key_insights": [f"Contains {df_info['shape'][0]} rows and {df_info['shape'][1]} columns."],
                "smart_visualizations": [],
                "parse_error": str(e)
            }
        except Exception as e:
            return {"error": f"Analysis failed: {str(e)}"}
    
    def process_chat_message(self, message: str, df_info: Dict[str, Any], chat_history: list = None) -> Dict[str, Any]:
        """
        Process a chat message and return actionable results with data
        """
        if not self.client:
            return {"error": "Gemini API not configured. Please provide an API key."}
        
        history_context = ""
        if chat_history:
            history_context = "\n".join([f"{m['role']}: {m['content']}" for m in (chat_history[-5:] if chat_history else [])])
        
        prompt = f"""You are an expert data analyst assistant. The user wants to interact with their dataset.

CRITICAL: Classify the user's intent:
- VIEW: User wants to SEE/QUERY data (counts, sums, statistics, filtered data) → MUST create 'result' variable
- EDIT: User wants to MODIFY data (add columns, remove rows, transform values) → Modify 'df'
- VISUALIZE: User wants a chart or graph

Current Dataset:
- Shape: {df_info['shape'][0]} rows × {df_info['shape'][1]} columns  
- Columns: {df_info['columns']}
- Data Types: {json.dumps(df_info['dtypes'])}
- Sample: {json.dumps(df_info['sample'])}

Chat History:
{history_context}

User Message: {message}

RESPOND IN JSON:
{{
    "intent": "view/edit/visualize",
    "response_text": "Include the ACTUAL computed value/answer in this text. Example: 'The total sales in Asia is $45,230'",
    "action_type": "show_table/show_stats/show_chart/modify_data",
    "is_modification": false,
    
    "python_code": "REQUIRED CODE - see examples below",
    
    "result_format": {{
        "type": "table/stats/single_value/chart",
        "title": "Title for display"
    }},
    
    "visualization_config": {{
        "type": "bar/line/pie/scatter",
        "title": "Chart title",
        "x_column": "column_name",
        "y_column": "column_name"
    }}
}}

PYTHON CODE EXAMPLES - ALWAYS USE 'result' FOR VIEW QUERIES:

For "show total sales in Asia":
result = df[df['Region'] == 'Asia']['Sales'].sum()

For "show sales by region":
result = df.groupby('Region')['Sales'].sum()

For "count employees":
result = len(df)

For "show data where age > 30":
result = df[df['Age'] > 30]

For EDIT "remove rows where age < 30":
df = df[df['Age'] >= 30]

CRITICAL RULES:
1. For VIEW queries: ALWAYS assign to 'result' variable - this is MANDATORY
2. For EDIT operations: Modify 'df' and set is_modification=true  
3. Use EXACT column names from the dataset (case-sensitive)
4. Include the computed answer in response_text
5. Return ONLY valid JSON"""

        try:
            response_text = self._generate_content(prompt)
            if not response_text:
                # Fallback response
                return {
                    "intent": "insight",
                    "response_text": "I'm having trouble connecting to the AI service right now.",
                    "action_type": "explain"
                }

            clean_text = self._clean_json_response(response_text)
            result = json.loads(clean_text)
            
            # Ensure required fields exist
            result.setdefault('intent', 'insight')
            result.setdefault('response_text', 'I understood your request.')
            result.setdefault('action_type', 'explain')
            
            return result
        except json.JSONDecodeError:
            # Try to extract useful info even if JSON parsing fails
            return {
                "intent": "insight",
                "response_text": response_text if response_text else "I'm processing your request.",
                "action_type": "explain"
            }
        except Exception as e:
            return {"error": f"Failed to process message: {str(e)}"}
    
    def generate_smart_charts(self, df_info: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate intelligent chart recommendations based on data understanding"""
        if not self.client:
            return []
        
        prompt = f"""You are a data visualization expert. Based on this dataset, recommend the most insightful charts.

Dataset:
- Columns: {df_info['columns']}
- Types: {json.dumps(df_info['dtypes'])}
- Sample: {json.dumps(df_info['sample'])}
- Stats: {json.dumps(df_info.get('stats', {}))}

Return a JSON array of 4-6 chart configurations that would provide the MOST VALUE for understanding this data:

[
    {{
        "type": "bar/line/pie/scatter/histogram/box",
        "title": "Insightful title",
        "x_column": "exact_column_name",
        "y_column": "exact_column_name_or_null",
        "aggregation": "sum/mean/count/none",
        "top_n": 10,
        "sort_by": "value/name",
        "priority": 1
    }}
]

Rules:
1. Use EXACT column names
2. Prioritize charts that reveal actionable insights
3. Include a mix of chart types appropriate for the data
4. For categorical data: pie charts, bar charts
5. For numeric data: histograms, scatter plots
6. For time series: line charts
7. Return ONLY the JSON array"""

        try:
            response_text = self._generate_content(prompt)
            if not response_text:
                return []
                
            clean_text = self._clean_json_response(response_text)
            charts = json.loads(clean_text)
            return charts if isinstance(charts, list) else []
        except:
            return []
    
    def generate_insight_for_chart(self, chart_type: str, chart_data: Dict[str, Any]) -> str:
        """Generate a brief insight for a specific chart"""
        if not self.client:
            return "AI insights unavailable."
        
        prompt = f"""Based on this chart data, provide a one-sentence insight:
Chart Type: {chart_type}
Data: {json.dumps(chart_data)}

Respond with ONLY the insight sentence, no additional formatting."""
        
        try:
            response_text = self._generate_content(prompt)
            return response_text.strip() if response_text else "Visualization generated successfully."
        except:
            return "Visualization generated successfully."
    
    def explain_result(self, result_data: Any, query: str) -> str:
        """Explain the result of a data query in plain language"""
        if not self.client:
            return ""
        
        prompt = f"""The user asked: "{query}"
        
The result was: {json.dumps(result_data) if isinstance(result_data, (dict, list)) else str(result_data)}

Provide a 1-2 sentence plain English explanation of what this result means. Be specific with numbers."""

        try:
            response_text = self._generate_content(prompt)
            return response_text.strip() if response_text else ""
        except:
            return ""
