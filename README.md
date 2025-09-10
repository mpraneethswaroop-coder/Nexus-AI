# AI Assistant - Enhanced Version

A comprehensive AI-powered assistant application built with Streamlit, featuring advanced capabilities including model training, data visualization, calendar management, and more.

## 🚀 Features

### Core Features
- **Chat Interface**: Interactive AI chat with Gemini integration
- **Voice Assistant**: Speech-to-text and text-to-speech capabilities
- **Weather Information**: Real-time weather data
- **News Search**: Latest news from various sources
- **Flight Tracking**: Real-time flight information

### New Enhanced Features
- **📚 History Management**: Complete conversation history with search and filtering
- **📅 Calendar & Reminders**: Event scheduling and reminder system
- **📊 Dataset Management**: Upload, manage, and analyze datasets
- **🤖 Model Training**: Train custom AI models using transformers
- **📈 Analytics Dashboard**: Comprehensive data visualization with Plotly
- **🔐 User Authentication**: Secure login and user management

## 🛠️ Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Quick Setup
1. Clone the repository:
```bash
git clone <repository-url>
cd ai_assistant
```

2. Run the setup script:
```bash
python setup.py
```

3. Start the application:
```bash
streamlit run app.py
```

### Manual Setup
1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create necessary directories:
```bash
mkdir datasets models logs database
```

3. Initialize the database:
```bash
python -c "from config.db_config import init_db; init_db()"
```

4. Run the application:
```bash
streamlit run app.py
```

## 📋 Requirements

The application requires the following packages (automatically installed via requirements.txt):

### Core Dependencies
- `streamlit==1.32.0` - Web application framework
- `google-generativeai==0.3.2` - Google Gemini AI integration
- `langchain==0.1.0` - LangChain framework
- `transformers==4.36.0` - Hugging Face transformers
- `torch==2.1.0` - PyTorch for model training

### Data Processing
- `pandas==2.1.0` - Data manipulation
- `numpy==1.24.0` - Numerical computing
- `datasets==2.14.0` - Hugging Face datasets

### Visualization
- `matplotlib==3.7.0` - Basic plotting
- `seaborn==0.12.0` - Statistical visualization
- `plotly==5.17.0` - Interactive charts
- `streamlit-plotly-events==0.0.6` - Plotly integration

### UI Components
- `streamlit-option-menu==0.3.6` - Enhanced navigation
- `streamlit-calendar==0.1.0` - Calendar widget
- `streamlit-extras==0.3.0` - Additional UI components

### Database & Utilities
- `sqlalchemy==2.0.0` - Database ORM
- `python-dateutil==2.8.2` - Date utilities
- `schedule==1.2.0` - Task scheduling

## 🗄️ Database Schema

The application uses SQLite with the following tables:

- **users**: User authentication and profile data
- **conversation_history**: Chat and interaction history
- **calendar_events**: Calendar events and reminders
- **datasets**: Uploaded dataset metadata
- **model_training_history**: AI model training records
- **analytics_data**: Analytics and metrics data

## 🎯 Usage Guide

### Getting Started
1. **Sign Up/Login**: Create an account or login to access features
2. **Navigation**: Use the horizontal menu to switch between features
3. **Chat**: Start conversations with the AI assistant
4. **History**: View and search past conversations

### Dataset Management
1. **Upload**: Upload CSV, Excel, JSON, or Parquet files
2. **View**: Browse dataset information and statistics
3. **Analyze**: Get detailed insights about your data

### Model Training
1. **Prepare Data**: Upload datasets with text and label columns
2. **Select Model**: Choose from sentiment analysis or text classification
3. **Train**: Start training with progress tracking
4. **Monitor**: View training history and performance metrics

### Calendar & Reminders
1. **Add Events**: Create calendar events with descriptions
2. **Set Reminders**: Configure reminder notifications
3. **View Schedule**: Browse upcoming events and reminders

### Analytics Dashboard
1. **Overview**: View key metrics and statistics
2. **Charts**: Interactive visualizations of your data
3. **Trends**: Track activity patterns over time

## 🔧 Configuration

### API Keys
Configure the following API keys in `app.py`:

```python
WEATHER_API_KEY = "your_openweather_api_key"
FLIGHT_API_KEY = "your_aviationstack_api_key"
NEWS_API_KEY = "your_newsapi_key"
GOOGLE_API_KEY = "your_google_gemini_api_key"
```

### Database
The application uses SQLite by default. Database files are stored in the `database/` directory.

## 📁 Project Structure

```
ai_assistant/
├── app.py                 # Main application file
├── setup.py              # Setup script
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── config/
│   └── db_config.py     # Database configuration
├── components/
│   └── auth_ui.py       # Authentication UI components
├── middleware/
│   └── auth_middleware.py # Authentication middleware
├── models/
│   └── user.py          # User data model
├── services/
│   ├── auth_service.py  # Authentication service
│   ├── history_service.py # History management
│   ├── calendar_service.py # Calendar management
│   ├── dataset_service.py # Dataset management
│   ├── model_training_service.py # Model training
│   └── analytics_service.py # Analytics and visualization
├── database/
│   └── users.db         # SQLite database
├── datasets/            # Uploaded datasets
├── models/              # Trained models
└── logs/                # Training logs
```

## 🚀 Advanced Features

### Model Training
- Support for sentiment analysis and text classification
- Multiple pre-trained models (DistilBERT, BERT, RoBERTa)
- Automatic evaluation and metrics calculation
- Training history tracking

### Data Visualization
- Interactive charts with Plotly
- Real-time analytics dashboard
- Export capabilities for reports
- Customizable visualizations

### Calendar Integration
- Event scheduling with date/time pickers
- Reminder system with notifications
- Monthly and daily views
- Event management (create, update, delete)

## 🔒 Security

- User authentication with secure password hashing
- Session management
- User-specific data isolation
- Input validation and sanitization

## 🐛 Troubleshooting

### Common Issues

1. **Import Errors**: Ensure all dependencies are installed
   ```bash
   pip install -r requirements.txt
   ```

2. **Database Errors**: Reinitialize the database
   ```bash
   python -c "from config.db_config import init_db; init_db()"
   ```

3. **API Errors**: Check API key configuration in `app.py`

4. **File Upload Issues**: Ensure proper file permissions and directory structure

### Performance Tips

- Use smaller datasets for faster model training
- Clear conversation history periodically
- Monitor disk space for uploaded datasets
- Use appropriate batch sizes for training

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Streamlit team for the excellent web framework
- Hugging Face for the transformers library
- Google for the Gemini AI API
- Plotly for interactive visualization capabilities

## 📞 Support

For support and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review the documentation

---

**Happy coding! 🎉**
