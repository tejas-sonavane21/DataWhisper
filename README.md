# Smart Data Analyser

An AI-powered conversational data analytics platform that allows users to upload CSV datasets and interact with them using natural language. Powered by Google Gemini API.

## Features

- 📊 **Auto-Analysis**: Automatic data analysis and insights generation on upload
- 🤖 **AI-Powered Chat**: Natural language interaction with your data
- 📈 **Interactive Visualizations**: Auto-generated charts and graphs
- ⚡ **CRUD Operations**: Modify datasets using natural language commands
- 💾 **Export**: Download modified datasets
- 🎨 **Modern UI**: Beautiful dark theme with glassmorphism effects

## Setup

### 1. Install Dependencies

```bash
cd d:\Anti_Projects\AI_Data_Analyser
pip install -r requirements.txt
```

### 2. Configure Environment

Edit `.env` and add your API key:
```
GEMINI_API_KEY=your_api_key_here
```

Or you can enter the API key directly in the web interface.

### 3. Run the Application

```bash
python app.py
```

The application will be available at: **http://localhost:5000**

## Usage

1. **Enter API Key**: Add your Gemini API key in the sidebar (or set it in `.env`)
2. **Upload CSV**: Drag and drop or click to upload your CSV file
3. **View Analysis**: See auto-generated insights, statistics, and charts
4. **Chat**: Use the chat panel to ask questions or perform operations:
   - "Summarize this data"
   - "Show sales by department"
   - "Remove rows where salary is less than 60000"
   - "Add a column for salary bonus (10% of salary)"
   - "What are the key trends?"
5. **Download**: Export your modified dataset when done

## Sample Queries

- "What is the average salary by department?"
- "Show me a pie chart of employees by city"
- "Filter data to show only Engineering department"
- "Remove duplicate rows"
- "Sort by salary in descending order"
- "Give me insights about employee performance"

## Tech Stack

- **Backend**: Python, Flask
- **AI**: Google Gemini API
- **Data Processing**: Pandas, NumPy
- **Visualizations**: Plotly
- **Frontend**: HTML5, CSS3, JavaScript

## Project Structure

```
Smart_Data_Analyser/
├── app.py                 # Flask application
├── config.py              # Configuration
├── requirements.txt       # Dependencies
├── services/
│   ├── gemini_service.py  # AI integration
│   ├── data_service.py    # Data processing
│   └── chart_service.py   # Visualization
├── routes/
│   ├── main.py            # Page routes
│   └── api.py             # API endpoints
├── templates/
│   └── index.html         # Dashboard
├── static/
│   ├── css/style.css      # Styles
│   └── js/                # JavaScript
└── sample_data.csv        # Test data
```


## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
