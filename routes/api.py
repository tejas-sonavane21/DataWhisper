"""
API Routes - Handles all data and chat API endpoints
Enhanced with smart query execution and result display
"""
from flask import Blueprint, request, jsonify, session, send_file
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np
import io
import os
import json

api_bp = Blueprint('api', __name__, url_prefix='/api')

# Services will be initialized by the app
data_service = None
gemini_service = None
chart_service = None


def init_services(data_svc, gemini_svc, chart_svc):
    """Initialize services from app context"""
    global data_service, gemini_service, chart_service
    data_service = data_svc
    gemini_service = gemini_svc
    chart_service = chart_svc


def allowed_file(filename, allowed_extensions):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions


def serialize_result(result):
    """Convert pandas/numpy results to JSON-serializable format"""
    if result is None:
        return None
    
    if isinstance(result, pd.DataFrame):
        return {
            'type': 'dataframe',
            'data': json.loads(result.to_json(orient='records', default_handler=str)),
            'columns': list(result.columns),
            'shape': list(result.shape)
        }
    elif isinstance(result, pd.Series):
        return {
            'type': 'series',
            'data': {str(k): v for k, v in result.to_dict().items()},
            'name': str(result.name) if result.name else 'Result',
            'length': len(result)
        }
    elif isinstance(result, (np.integer, np.floating)):
        return {'type': 'number', 'value': float(result)}
    elif isinstance(result, (int, float)):
        return {'type': 'number', 'value': result}
    elif isinstance(result, str):
        return {'type': 'string', 'value': result}
    elif isinstance(result, dict):
        return {'type': 'dict', 'data': result}
    elif isinstance(result, list):
        return {'type': 'list', 'data': result}
    else:
        return {'type': 'string', 'value': str(result)}


@api_bp.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload (CSV, Excel, SQLite) and initial analysis with smart charts"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename, {'csv', 'xlsx', 'db'}):
        return jsonify({'error': 'Only CSV, Excel (.xlsx), and SQLite (.db) files are allowed'}), 400
    
    try:
        # Read and load the file
        file_content = file.read()
        filename = secure_filename(file.filename)
        
        # Determine file type and use appropriate loader
        file_extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
        
        if file_extension == 'csv':
            success, message = data_service.load_csv(file_content, filename)
        elif file_extension == 'xlsx':
            success, message = data_service.load_excel(file_content, filename)
        elif file_extension == 'db':
            success, message = data_service.load_database(file_content, filename)
        else:
            return jsonify({'error': f'Unsupported file type: .{file_extension}'}), 400
        
        if not success:
            return jsonify({'error': message}), 400
        
        # Get dataset info
        df_info = data_service.get_df_info()
        quick_stats = data_service.get_quick_stats()
        
        # Get AI analysis with smart visualization recommendations
        ai_analysis = gemini_service.analyze_dataset(df_info)
        
        # Generate smart charts based on AI recommendations
        chart_service.set_dataframe(data_service.df)
        
        # Use AI-recommended visualizations if available
        if ai_analysis.get('smart_visualizations'):
            charts = chart_service.generate_smart_charts(ai_analysis['smart_visualizations'])
        else:
            # Fallback to auto-generated charts
            charts = chart_service.generate_auto_charts()
        
        # Store in session
        session['has_data'] = True
        session['filename'] = filename
        
        return jsonify({
            'success': True,
            'message': message,
            'info': df_info,
            'stats': quick_stats,
            'charts': charts,
            'analysis': ai_analysis
        })
    
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@api_bp.route('/chat', methods=['POST'])
def chat():
    """Handle chat messages with proper query execution and result display"""
    data = request.get_json()
    message = data.get('message', '').strip()
    
    if not message:
        return jsonify({'error': 'Message is required'}), 400
    
    if data_service.df is None:
        return jsonify({'error': 'Please upload a dataset first'}), 400
    
    # Get chat history from session
    chat_history = session.get('chat_history', [])
    
    # Get current dataset info
    df_info = data_service.get_df_info()
    
    # Process with Gemini
    response = gemini_service.process_chat_message(message, df_info, chat_history)
    
    if 'error' in response:
        return jsonify({'error': response['error']}), 500
    
    result = {
        'response_text': response.get('response_text', ''),
        'intent': response.get('intent', 'insight'),
        'action_type': response.get('action_type', 'explain'),
        'action_performed': False,
        'chart': None,
        'data_changed': False,
        'query_result': None,
        'result_table': None
    }
    
    # Execute code if provided
    python_code = response.get('python_code')
    if python_code:
        success, exec_message, exec_result = data_service.execute_code(python_code)
        
        result['action_performed'] = True
        result['code_executed'] = python_code
        result['execution_success'] = success
        result['execution_message'] = exec_message
        
        if success:
            # Determine if this was an EDIT operation (modifies data) vs VIEW (just queries)
            intent = response.get('intent', 'view')
            is_edit = response.get('is_modification', False)
            
            # Detect modification patterns in code
            code_modifies_data = any(pattern in python_code for pattern in [
                'df =', 'df[', 'df.drop', 'df.rename', 'df.replace', 
                'df.fillna', 'df.dropna', 'df.sort', 'df.assign',
                '.drop(', '.rename(', '.replace(', '.fillna(', '.dropna('
            ])
            
            # It's an edit if AI says so OR if code modifies the dataframe
            if intent == 'edit' or is_edit or (code_modifies_data and 'result' not in python_code):
                result['data_changed'] = True
                result['is_modification'] = True
                chart_service.set_dataframe(data_service.df)
                result['updated_stats'] = data_service.get_quick_stats()
            
            # Serialize and return query results
            if exec_result is not None:
                serialized = serialize_result(exec_result)
                result['query_result'] = serialized
                
                # Create a table display for dataframe/series results
                if serialized['type'] == 'dataframe':
                    result['result_table'] = {
                        'columns': serialized['columns'],
                        'data': serialized['data'][:50],  # Limit to 50 rows
                        'total_rows': serialized['shape'][0]
                    }
                elif serialized['type'] == 'series':
                    # Convert series to table format
                    result['result_table'] = {
                        'columns': ['Category', serialized['name']],
                        'data': [{'Category': k, serialized['name']: v} for k, v in list(serialized['data'].items())[:50]],
                        'total_rows': serialized['length']
                    }
                elif serialized['type'] == 'number':
                    result['single_value'] = {
                        'value': serialized['value'],
                        'formatted': f"{serialized['value']:,.2f}" if isinstance(serialized['value'], float) else str(serialized['value'])
                    }
                
                # Try to create a chart from the result
                if response.get('visualization_config') and serialized['type'] in ['series', 'dataframe']:
                    viz_config = response['visualization_config']
                    chart_service.set_dataframe(data_service.df)
                    chart = chart_service.create_result_chart(exec_result, viz_config)
                    if chart:
                        result['chart'] = chart
    
    # Generate visualization if requested (without code execution)
    if not result.get('chart') and response.get('visualization_config'):
        viz_config = response['visualization_config']
        chart_service.set_dataframe(data_service.df)
        chart = chart_service.create_smart_chart(viz_config)
        if chart:
            result['chart'] = chart
    
    # Update chat history
    chat_history.append({'role': 'user', 'content': message})
    chat_history.append({'role': 'assistant', 'content': response.get('response_text', '')})
    
    # Keep only last 20 messages
    session['chat_history'] = chat_history[-20:]
    
    return jsonify(result)


@api_bp.route('/table', methods=['GET'])
def get_table():
    """Get paginated table data"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('page_size', 50, type=int)
    
    table_data = data_service.get_table_data(page, page_size)
    return jsonify(table_data)


@api_bp.route('/stats', methods=['GET'])
def get_stats():
    """Get quick statistics"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    return jsonify(data_service.get_quick_stats())


@api_bp.route('/info', methods=['GET'])
def get_info():
    """Get full dataset info"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    return jsonify(data_service.get_df_info())


@api_bp.route('/column/<column_name>', methods=['GET'])
def get_column(column_name):
    """Get detailed column information"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    return jsonify(data_service.get_column_data(column_name))


@api_bp.route('/charts', methods=['GET'])
def get_charts():
    """Get smart charts"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    chart_service.set_dataframe(data_service.df)
    df_info = data_service.get_df_info()
    
    # Try to get AI recommendations
    ai_charts = gemini_service.generate_smart_charts(df_info)
    
    if ai_charts:
        charts = chart_service.generate_smart_charts(ai_charts)
    else:
        charts = chart_service.generate_auto_charts()
    
    return jsonify({'charts': charts})


@api_bp.route('/download', methods=['GET'])
def download():
    """Download the current dataset as CSV"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    csv_bytes = data_service.export_csv()
    
    # Create filename with _modified suffix
    original_name = data_service.filename or 'dataset'
    if original_name.endswith('.csv'):
        original_name = original_name[:-4]
    download_name = f"{original_name}_modified.csv"
    
    return send_file(
        io.BytesIO(csv_bytes),
        mimetype='text/csv',
        as_attachment=True,
        download_name=download_name
    )


@api_bp.route('/reset', methods=['POST'])
def reset():
    """Reset dataset to original state"""
    if data_service.df is None:
        return jsonify({'error': 'No dataset loaded'}), 400
    
    success, message = data_service.reset_to_original()
    
    if success:
        chart_service.set_dataframe(data_service.df)
        return jsonify({
            'success': True,
            'message': message,
            'stats': data_service.get_quick_stats()
        })
    
    return jsonify({'error': message}), 400


@api_bp.route('/set-api-key', methods=['POST'])
def set_api_key():
    """Set Gemini API key"""
    data = request.get_json()
    api_key = data.get('api_key', '').strip()
    
    if not api_key:
        return jsonify({'error': 'API key is required'}), 400
    
    gemini_service.set_api_key(api_key)
    session['api_key_set'] = True
    
    return jsonify({'success': True, 'message': 'API key configured successfully'})


@api_bp.route('/clear-chat', methods=['POST'])
def clear_chat():
    """Clear chat history"""
    session['chat_history'] = []
    return jsonify({'success': True, 'message': 'Chat history cleared'})
